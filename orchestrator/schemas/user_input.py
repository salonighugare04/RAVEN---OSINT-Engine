from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, field_validator, model_validator
from enum import Enum


class SearchMode(str, Enum):
    FAST = "fast"
    BALANCED = "balanced"
    DEEP = "deep"


class UserInput(BaseModel):
    username: Optional[str] = Field(None)
    usernames: Optional[List[str]] = Field(None)
    email: Optional[str] = Field(None)
    emails: Optional[List[str]] = Field(None)
    phone: Optional[str] = Field(None)
    mode: SearchMode = Field(SearchMode.BALANCED)
    timeout: int = Field(120, ge=10, le=600)
    max_parallel: int = Field(4, ge=1, le=10)
    max_iterations: int = Field(1, ge=1, le=3)
    report_format: List[str] = Field(["json", "text"])
    save_raw: bool = Field(False)

    @field_validator("username", "usernames")
    @classmethod
    def validate_username(cls, v):
        if v is None:
            return None
        if isinstance(v, str):
            if ',' in v or ';' in v:
                split = v.replace(";", ",").split(",")
                return [u.strip().lower() for u in split if u.strip()]
            return [v.strip().lower()] if v.strip() else None
        return [u.strip().lower() for u in v if u.strip()] if v else None

    @model_validator(mode='after')
    def normalize_identifiers(self):
        all_usernames = []
        
        if self.username:
            if isinstance(self.username, list):
                all_usernames.extend(self.username)
            else:
                all_usernames.append(self.username)
        
        if self.usernames:
            all_usernames.extend(self.usernames)
        
        if all_usernames:
            unique = list(dict.fromkeys(all_usernames))
            self.usernames = unique
            self.username = unique[0]
        
        if not any([self.username, self.email, self.phone]):
            raise ValueError("Must provide username, email, or phone")
        
        return self

    def get_all_usernames(self) -> List[str]:
        return self.usernames or ([self.username] if self.username else [])

    def is_batch(self) -> bool:
        return len(self.get_all_usernames()) > 1

    def get_identifiers(self) -> Dict[str, Any]:
        return {
            "username": self.username,
            "email": self.email,
            "phone": self.phone,
            "usernames": self.usernames,
            "emails": self.emails
        }