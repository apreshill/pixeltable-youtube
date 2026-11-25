"""A second writer to the same table. It never imports SellerNotes or schema.py."""

import pixeltable as pxt

BASE = 'https://raw.githubusercontent.com/apreshill/pixeltable-marketplace/main/samples/'
CLIP = 'https://raw.githubusercontent.com/pixeltable/pixeltable/main/tests/data/videos/bangkok_half_res.mp4'

listings = pxt.get_table('inserts_demo.listings')

row = {
    'name': 'salt lamp',
    'photo': BASE + 'salt-lamp-1.jpg',
    'clip': CLIP,
    'notes': {'brand': 'Lumina', 'year_bought': 2019},  # no has_original_box
}
try:
    listings.insert([row])
except pxt.Error as e:
    print(str(e).splitlines()[0])  # the error, without the row
print('rows:', listings.count())
