"""One row per listing: a photo, a short clip, and the seller's notes, each checked against its column type on insert."""

import pixeltable as pxt
from pydantic import BaseModel


class SellerNotes(BaseModel):
    """What a seller types in with a listing."""

    brand: str
    year_bought: int
    has_original_box: bool


TableModel = pxt.model_base()


class Listings(TableModel, name='listings'):
    name: pxt.String
    photo: pxt.Image
    clip: pxt.Video
    notes: pxt.Json[SellerNotes]
