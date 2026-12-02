"""
PDF Report Configuration - Customizable fonts, colors, sizes
"""
from dataclasses import dataclass
from typing import Tuple

@dataclass
class FontConfig:
    """Font settings"""
    title_font: str = "Helvetica-Bold"
    heading_font: str = "Helvetica-Bold"
    body_font: str = "Times-Roman" # Changed to Times New Roman
    mono_font: str = "Courier"
    
    title_size: int = 22
    heading_size: int = 14
    subheading_size: int = 11
    body_size: int = 12 # Set to 12
    small_size: int = 9
    watermark_size: int = 8

@dataclass
class ColorConfig:
    """Color settings (hex)"""
    primary: str = "#1f4788" # Dark blue
    secondary: str = "#2d5aa0" # Medium blue
    accent: str = "#e8f0f8" # Light blue
    text: str = "#000000" # Black
    light_bg: str = "#f5f5f5" # Light gray
    border: str = "#cccccc" # Gray
    watermark: str = "#808080" # Dark gray

@dataclass
class SpacingConfig:
    """Spacing settings (in inches)"""
    margin_top: float = 0.5
    margin_bottom: float = 0.5
    margin_left: float = 0.5
    margin_right: float = 0.5
    
    section_space_before: float = 0.08
    section_space_after: float = 0.08
    paragraph_space: float = 0.1
    table_space: float = 0.15
    line_space: float = 0.06

@dataclass
class PDFConfig:
    """Complete PDF configuration"""
    font: FontConfig = None
    color: ColorConfig = None
    spacing: SpacingConfig = None
    
    # Page settings
    page_width: float = 8.5
    page_height: float = 11.0
    
    def __post_init__(self):
        if self.font is None:
            self.font = FontConfig()
        if self.color is None:
            self.color = ColorConfig()
        if self.spacing is None:
            self.spacing = SpacingConfig()

# Default config
DEFAULT_PDF_CONFIG = PDFConfig()

# Alternative configs
PROFESSIONAL_CONFIG = PDFConfig(
    font=FontConfig(
        title_font="Helvetica-Bold",
        heading_font="Helvetica-Bold",
        body_font="Times-Roman",
        body_size=12
    ),
    color=ColorConfig(
        primary="#1f4788",
        secondary="#2d5aa0",
        accent="#e8f0f8"
    )
)

MINIMAL_CONFIG = PDFConfig(
    font=FontConfig(
        title_font="Helvetica-Bold",
        heading_font="Helvetica",
        body_font="Times-Roman",
        body_size=11
    ),
    color=ColorConfig(
        primary="#000000",
        secondary="#333333",
        accent="#f0f0f0"
    )
)

def get_pdf_config(config_name: str = "default") -> PDFConfig:
    """Get PDF config by name"""
    configs = {
        "default": DEFAULT_PDF_CONFIG,
        "professional": PROFESSIONAL_CONFIG,
        "minimal": MINIMAL_CONFIG,
    }
    return configs.get(config_name, DEFAULT_PDF_CONFIG)