"""Checks behind lines in the script and README that the notebook doesn't show. No model calls.

Run from an empty scratch folder, in a sandbox Pixeltable home: it creates `verify_claims` there, and text files in the working directory.
"""

from pathlib import Path
from typing import Literal

import pixeltable as pxt
from pydantic import BaseModel, field_validator

BASE = 'https://raw.githubusercontent.com/apreshill/pixeltable-marketplace/main/samples/'
print('pixeltable', pxt.__version__)


class SellerNotes(BaseModel):
    brand: str
    year_bought: int
    has_original_box: bool


def show(label, call):
    try:
        r = call()
        print(f'{label}: OK', r if r is not None else '')
    except Exception as e:
        print(f'{label}: {type(e).__name__}: {str(e).splitlines()[0][:200]}')


pxt.drop_dir('verify_claims', force=True, if_not_exists='ignore')
pxt.create_dir('verify_claims')
notes = {'brand': 'Lumina', 'year_bought': 2021, 'has_original_box': False}
Path('text.jpg').write_text('this is text, not a photo\n')
Path('text.mp4').write_text('this is text, not a video\n')

print('\n--- 1. what pxt.Json[SellerNotes] refuses on insert, and what Pydantic does with the same dict')
t = pxt.create_table('verify_claims.notes', {'notes': pxt.Json[SellerNotes]})
for label, bad in [
    ('a numeric string for an int', {**notes, 'year_bought': '2021'}),
    ('an extra key', {**notes, 'color': 'black'}),
    ('a missing key', {'brand': 'Lumina', 'year_bought': 2019}),
]:
    show(f'insert, {label}', lambda bad=bad: t.insert([{'notes': bad}]))
    show(f'SellerNotes.model_validate, {label}', lambda bad=bad: SellerNotes.model_validate(bad))

print('\n--- 2. the caveat: validators, Literal values, and defaults')


class Checked(BaseModel):
    brand: str
    condition: Literal['new', 'like new', 'good', 'fair']
    year_bought: int = 2020

    @field_validator('brand')
    @classmethod
    def brand_not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError('brand is blank')
        return v


c = pxt.create_table('verify_claims.caveats', {'label': pxt.String, 'notes': pxt.Json[Checked]})
show('insert, a value its validator rejects', lambda: c.insert([{'label': 'validator', 'notes': {'brand': '  ', 'condition': 'good', 'year_bought': 2021}}]))
show('insert, a value outside the Literal', lambda: c.insert([{'label': 'Literal', 'notes': {'brand': 'Lumina', 'condition': 'barely used', 'year_bought': 2021}}]))
show('insert, a field with a default left out', lambda: c.insert([{'label': 'default', 'notes': {'brand': 'Lumina', 'condition': 'good'}}]))
for row in c.select(c.label, c.notes).order_by(c.label).collect():
    try:
        m = Checked.model_validate(row['notes'])
        print(f"{row['label']}: stored {row['notes']} | model_validate gives {m!r}")
    except Exception as e:
        print(f"{row['label']}: stored {row['notes']} | model_validate raises: {str(e).splitlines()[2].strip()}")

print('\n--- 3. a Video column validates the media file too')
v = pxt.create_table('verify_claims.clips', {'clip': pxt.Video})
show('insert, a text file named .mp4', lambda: v.insert([{'clip': 'text.mp4'}]))

print('\n--- 4. the same bad notes in a plain pxt.Json column, with no model')
j = pxt.create_table('verify_claims.plain', {'notes': pxt.Json})
show('insert, a string for year_bought', lambda: j.insert([{'notes': {**notes, 'year_bought': 'last year'}}]))
print(j.select(j.notes).collect())

print('\n--- 5. what update checks')
p = pxt.create_table('verify_claims.listings', {'name': pxt.String, 'photo': pxt.Image, 'notes': pxt.Json[SellerNotes]})
p.insert([{'name': 'desk lamp', 'photo': BASE + 'desk-lamp-1.jpg', 'notes': notes}])
show('update notes, wrong type', lambda: p.update({'notes': {**notes, 'year_bought': 'last year'}}))
show('update photo, a path that does not exist', lambda: p.update({'photo': 'nope.jpg'}))
show('update photo, a text file named .jpg', lambda: p.update({'photo': 'text.jpg'}))
print(p.select(p.name, p.photo.errortype).collect())
show('read the photo after that update', lambda: p.select(p.photo.width).collect())
