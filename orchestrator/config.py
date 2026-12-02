from typing import Optional, List
from pydantic import BaseModel, Field
from pathlib import Path
import os
from pathlib import Path
from dotenv import load_dotenv
import logging
# Load environment variables
env_path = Path(__file__).parent.parent / ".env"
load_dotenv(dotenv_path=env_path,override=True)
SCRAPINGBEE_API_KEY = os.getenv("SCRAPINGBEE_API_KEY", "")

# Add to LLMConfig class: 

class LLMConfig(BaseModel):
    """LLM provider configuration"""
    provider: str = Field(default="ollama", description="openai, gemini, ollama, anthropic, or mock")
    
    # Model selection
    supervisor_model: str = Field(default="llama3.1:8b", description="Model for Supervisor")
    critic_model: str = Field(default="llama3.1:8b", description="Model for Critic")
    
    # API keys
    openai_api_key: Optional[str] = Field(default=None)
    gemini_api_key: Optional[str] = Field(default=None)
    anthropic_api_key: Optional[str] = Field(default=None)
    
    # Ollama settings
    ollama_base_url: str = Field(default="http://localhost:11434", description="Ollama server URL")
    
    # ... rest stays the same
    
    # Generation parameters
    temperature: float = Field(default=0.1, ge=0.0, le=2.0, description="Lower = more deterministic")
    max_tokens: int = Field(default=2000, ge=100, le=8000)
    
    # Mock mode (for testing without API keys)
    mock_mode: bool = Field(default=False, description="Use fake LLM responses")
    
    @classmethod
    def from_env(cls) -> "LLMConfig":
        """Load configuration from environment variables"""
        return cls(
            provider=os.getenv("LLM_PROVIDER", "openai"),
            supervisor_model=os.getenv("SUPERVISOR_MODEL", "gpt-4o-mini"),
            critic_model=os.getenv("CRITIC_MODEL", "gpt-4o"),
            openai_api_key=os.getenv("OPENAI_API_KEY"),
            anthropic_api_key=os.getenv("ANTHROPIC_API_KEY"),
            mock_mode=os.getenv("MOCK_LLM_RESPONSES", "false").lower() == "true"
        )


class ExecutionConfig(BaseModel):
    """Tool execution configuration"""
    max_parallel_tools: int = Field(default=4, ge=1, le=10)
    tool_timeout: int = Field(default=120, ge=10, le=600, description="Seconds")
    max_iterations: int = Field(default=3, ge=1, le=10, description="Max supervisor loops")
    
    # Rate limiting
    sherlock_rate_limit: int = Field(default=10, description="Requests per minute")
    holehe_rate_limit: int = Field(default=5)
    maigret_rate_limit: int = Field(default=10)
    ghunt_rate_limit: int = Field(default=5)
    social_analyzer_rate_limit: int = Field(default=2)
    
    @classmethod
    def from_env(cls) -> "ExecutionConfig":
        """Load from environment"""
        return cls(
            max_parallel_tools=int(os.getenv("MAX_PARALLEL_TOOLS", "4")),
            tool_timeout=int(os.getenv("TOOL_TIMEOUT", "120")),
            sherlock_rate_limit=int(os.getenv("SHERLOCK_RATE_LIMIT", "10")),
            holehe_rate_limit=int(os. getenv("HOLEHE_RATE_LIMIT", "5")),
            maigret_rate_limit=int(os.getenv("MAIGRET_RATE_LIMIT", "10")),
            ghunt_rate_limit=int(os.getenv("GHUNT_RATE_LIMIT", "5")),
            social_analyzer_rate_limit=int(os.getenv("SOCIAL_ANALYZER_RATE_LIMIT", "2"))
        )


class OutputConfig(BaseModel):
    """Output and logging configuration"""
    output_dir: Path = Field(default=Path("./data/outputs"))
    log_dir: Path = Field(default=Path("./data/logs"))
    cache_dir: Path = Field(default=Path("./data/cache"))
    
    log_level: str = Field(default="INFO", description="DEBUG, INFO, WARNING, ERROR")
    report_formats: List[str] = Field(default=["json", "text"])
    save_raw_results: bool = Field(default=True)
    enable_caching: bool = Field(default=False, description="Cache tool results (future)")
    
    @classmethod
    def from_env(cls) -> "OutputConfig":
        """Load from environment"""
        formats_str = os.getenv("REPORT_FORMAT", "json,text")
        formats = [f.strip() for f in formats_str.split(",")]
        
        return cls(
            output_dir=Path(os.getenv("OUTPUT_DIR", "./data/outputs")),
            log_dir=Path(os.getenv("LOG_DIR", "./data/logs")),
            log_level=os.getenv("LOG_LEVEL", "INFO"),
            report_formats=formats,
            save_raw_results=os.getenv("SAVE_RAW_RESULTS", "true").lower() == "true",
            enable_caching=os.getenv("ENABLE_CACHING", "false").lower() == "true"
        )
    
    def ensure_directories(self):
        """Create output directories if they don't exist"""
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.cache_dir.mkdir(parents=True, exist_ok=True)


class OrchestratorConfig(BaseModel):
    """Complete orchestrator configuration"""
    model_config = {"populate_by_name": True} # Allow field name OR alias
    
    llm: LLMConfig = Field(default_factory=LLMConfig)
    execution: ExecutionConfig = Field(default_factory=ExecutionConfig)
    output: OutputConfig = Field(default_factory=OutputConfig)
    
    web_harvester_enabled: bool = Field(
        default=True,
        description="Enable web harvesting for profile enrichment",
        alias="WEB_HARVESTER_ENABLED"
    )
    
    scrapingbee_api_key: Optional[str] = Field(
        default=None,
        description="ScrapingBee API key for JS rendering",
        alias="SCRAPINGBEE_API_KEY"
    )
    
    web_harvester_tier1_timeout: int = Field(
        default=10,
        alias="WEB_HARVESTER_TIER1_TIMEOUT")

    web_harvester_tier2_timeout: int = Field(
        default=20,
        alias="WEB_HARVESTER_TIER2_TIMEOUT")
    web_harvester_rate_limit: int = Field(
        default=1,
        alias="WEB_HARVESTER_RATE_LIMIT")
    web_harvester_max_retries: int = Field(
        default=5,
        alias="WEB_HARVESTER_MAX_RETRIES"
        )
    web_harvester_user_agent: str = Field(
        default="RAVEN-OSINT-Scanner/1.0",
        alias="WEB_HARVESTER_USER_AGENT"
    )

    # ===== NEW: Shodan Configuration =====
    shodan_enabled: bool = Field(
        default=True,
        description="Enable Shodan for IP/DNS enrichment",
        alias="SHODAN_ENABLED"
    )
    
    shodan_api_key: Optional[str] = Field(
        default=None,
        description="Shodan API key for IP/DNS lookups",
        alias="SHODAN_API_KEY"
    )
    
    shodan_timeout: int = Field(
        default=30,
        description="Shodan search timeout",
        alias="SHODAN_TIMEOUT"
    )
    

    # Debug settings
    debug_mode: bool = Field(default=False)
    verbose_logging: bool = Field(default=False)
    
    @classmethod
    def from_env(cls) -> "OrchestratorConfig":
        """Load all configuration from environment"""
        return cls(
            llm=LLMConfig.from_env(),
            execution=ExecutionConfig.from_env(),
            output=OutputConfig.from_env(),
            
            web_harvester_enabled=os.getenv("WEB_HARVESTER_ENABLED", "true").lower() == "true",
            scrapingbee_api_key=os.getenv("SCRAPINGBEE_API_KEY"),
            web_harvester_tier1_timeout=int(os.getenv("WEB_HARVESTER_TIER1_TIMEOUT", "10")),
            web_harvester_tier2_timeout=int(os.getenv("WEB_HARVESTER_TIER2_TIMEOUT", "20")),
            web_harvester_rate_limit=int(os.getenv("WEB_HARVESTER_RATE_LIMIT", "1")),
            web_harvester_max_retries=int(os.getenv("WEB_HARVESTER_MAX_RETRIES", "5")),
            web_harvester_user_agent=os.getenv("WEB_HARVESTER_USER_AGENT", "RAVEN-OSINT-Scanner/1.0"),
            shodan_enabled=os.getenv("SHODAN_ENABLED", "true").lower() == "true",
            shodan_api_key=os.getenv("SHODAN_API_KEY"),
            shodan_timeout=int(os.getenv("SHODAN_TIMEOUT", "30")),
            debug_mode=os. getenv("DEBUG_MODE", "false").lower() == "true",
            verbose_logging=os. getenv("LOG_LEVEL", "INFO") == "DEBUG"
        )
    
    def validate_llm_config(self) -> bool:
        """Check if LLM is properly configured"""
        if self.llm.mock_mode:
            return True # Mock mode doesn't need API keys
        
        if self.llm.provider == "openai":
            return self.llm.openai_api_key is not None
        elif self.llm.provider == "anthropic":
            return self.llm.anthropic_api_key is not None
        
        return False


# Global configuration instance
_config: Optional[OrchestratorConfig] = None


def get_config() -> OrchestratorConfig:
    """Get or create global configuration"""
    global _config
    if _config is None:
        _config = OrchestratorConfig.from_env()
        _config.output.ensure_directories()
    return _config


def set_config(config: OrchestratorConfig):
    """Set global configuration (for testing)"""
    global _config
    _config = config



# Add this at the end of config.py

import logging
import sys


def setup_logging(output_config: OutputConfig):
    """
    Setup logging configuration.
    
    Args:
        output_config: OutputConfig with log settings
    """

    # FIX: Don't close existing handlers, just reuse them
    root_logger = logging.getLogger()
    
    # If already configured, don't reconfigure
    if root_logger. handlers:
        return
    

    # Ensure log directory exists
    output_config. ensure_directories()
    
    # Parse log level
    log_level = getattr(logging, output_config. log_level.upper(), logging.INFO)
    
    # Create formatters
    detailed_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    simple_formatter = logging.Formatter(
        '%(levelname)s: %(message)s'
    )
    
    # File handler (detailed)
    log_file = output_config.log_dir / "raven.log"
    file_handler = logging.FileHandler(log_file, mode='a', encoding='utf-8')
    file_handler.setLevel(logging.DEBUG) 
    file_handler.setFormatter(detailed_formatter)
    
    if sys.platform == 'win32':
        import io
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

    # Console handler (simple)
    console_handler = logging. StreamHandler(sys.stdout)
    console_handler.setLevel(log_level)
    console_handler.setFormatter(simple_formatter)
    
    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG)
    
    # Remove existing handlers
    root_logger.handlers. clear()
    
    # Add our handlers
    root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)
    
    # Silence noisy libraries
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("docker").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    
    logging.info(f" Logging initialized - Level: {output_config.log_level}, File: {log_file}")

    if sys.platform == 'win32':
        # Windows: Reconfigure stdout to UTF-8
        import io
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(log_level)
    console_handler.setFormatter(simple_formatter)
    
    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG)
    root_logger.handlers. clear()
    root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)
    
    # Silence noisy libraries
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("docker").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    
    logging.info(f"Logging initialized - Level: {output_config.log_level}, File: {log_file}")# Add to AppConfig class: 

# ... existing imports and code ...

from dataclasses import dataclass
from typing import Tuple

# ============================================================================
# PDF CONFIGURATION (NEW)
# ============================================================================

@dataclass
class FontConfig:
    """Font settings"""
    title_font: str = "Helvetica-Bold"
    heading_font: str = "Helvetica-Bold"
    body_font: str = "Times-Roman" # Times New Roman
    mono_font: str = "Courier"
    
    title_size: int = 22
    heading_size: int = 14
    subheading_size: int = 11
    body_size: int = 12 # 12pt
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


# Default configs
DEFAULT_PDF_CONFIG = PDFConfig()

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

PDF_CONFIGS = {
    "default": DEFAULT_PDF_CONFIG,
    "professional": PROFESSIONAL_CONFIG,
    "minimal": MINIMAL_CONFIG,
}


def get_pdf_config(config_name: str = "professional") -> PDFConfig:
    """Get PDF config by name"""
    return PDF_CONFIGS.get(config_name, DEFAULT_PDF_CONFIG)