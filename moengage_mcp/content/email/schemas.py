"""Pydantic models for MCP server component specifications."""

from typing import Annotated, Literal, Optional, Union

from pydantic import AliasChoices, BaseModel, Field


class HeaderComponent(BaseModel):
    type: Literal["header"] = "header"
    image_url: str = Field(validation_alias=AliasChoices("image_url", "logo_url"))
    link_url: str


class TitleComponent(BaseModel):
    type: Literal["title"] = "title"
    text: str
    level: Literal[1, 2] = 1
    align: str = "left"


class TextComponent(BaseModel):
    type: Literal["text"] = "text"
    text: str
    size: Literal["default", "small"] = "default"


class ButtonComponent(BaseModel):
    type: Literal["button"] = "button"
    text: str
    link: str = Field(validation_alias=AliasChoices("link", "url", "href"))
    align: str = "left"


class SpacerComponent(BaseModel):
    type: Literal["spacer"] = "spacer"
    height: int = 16


class DividerComponent(BaseModel):
    type: Literal["divider"] = "divider"


class ImageComponent(BaseModel):
    type: Literal["image"] = "image"
    image_url: str = Field(validation_alias=AliasChoices("image_url", "url", "src"))
    link_url: str


class DisclaimerComponent(BaseModel):
    type: Literal["disclaimer"] = "disclaimer"


class FooterComponent(BaseModel):
    type: Literal["footer"] = "footer"


class JinjaBlockComponent(BaseModel):
    type: Literal["jinja_block"] = "jinja_block"
    jinja_code: str


Component = Annotated[
    Union[
        HeaderComponent,
        TitleComponent,
        TextComponent,
        ButtonComponent,
        SpacerComponent,
        DividerComponent,
        ImageComponent,
        DisclaimerComponent,
        FooterComponent,
        JinjaBlockComponent,
    ],
    Field(discriminator="type"),
]


# ---------------------------------------------------------------------------
# Localization / patching models
# ---------------------------------------------------------------------------

class TranslationEntry(BaseModel):
    """A single localization entry mapping a content node ID to its localized copy.
    translated_text must contain natively written copy for the target market —
    not a word-for-word translation. Restructure or rewrite freely to sound natural."""
    id: str
    translated_text: str


class PatchEntry(BaseModel):
    """A single patch entry mapping a content node ID to new text."""
    id: str
    new_text: str


class ImageOverrideEntry(BaseModel):
    """Swap a specific image's URL and/or alt text during localization."""
    id: str                          # img_0, img_1, ... from analyze_template images list
    url: Optional[str] = None        # New src URL; omit to keep original
    alt_text: Optional[str] = None   # New alt text; omit to keep original
    link_url: Optional[str] = None   # New href for the wrapping <a>; omit to keep original
