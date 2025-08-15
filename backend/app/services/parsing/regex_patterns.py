import re

# Email pattern
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")

# Phone pattern - flexible to match various formats
PHONE_RE = re.compile(r"(?:\+?\d[\d\s\-().]{7,}\d)")

# Location hint words
LOCATION_HINT_WORDS = ["Address", "Location", "Based in"]

# Education keywords
EDU_KEYWORDS = ["Bachelor", "Master", r"B\.Sc", r"M\.Sc", "B.Tech", "B.E", "M.Tech", "PhD", "MBA"]

# Skills splitting pattern
SKILL_SPLIT_RE = re.compile(r"[;,/\n]")

# Years of experience pattern
YEAR_EXPERIENCE_RE = re.compile(r"(\d{1,2})(?:\+)?\s+(?:years|yrs)")

# Phone cleanup pattern
PHONE_CLEANUP_RE = re.compile(r"[^\d\s+()-]") 