from .github import extract_github_profile
from .opgg import extract_opgg_profile  # ← Add this

EXTRACTORS = {
    'github. com': extract_github_profile,
    'gist.github.com': extract_github_profile,
    'op.gg': extract_opgg_profile,  # ← Add this
    # ... more
}