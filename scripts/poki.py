"""Use the Poki page languages advertised by the games in the catalog."""

ENGLISH_GAMES = "https://poki.com/en/g/"

# Poki's URL prefixes can differ from its hreflang values. Only opt in
# languages with a matching destination for every game.
POKI_PATHS = {
    "de": "de", "es": "es", "fr": "fr", "hi": "hi", "hu": "hu", "id": "id",
    "it": "it", "ja": "jp", "ko": "kr", "nl": "nl", "pl": "pl", "pt-BR": "br",
    "ru": "ru", "sv": "se", "th": "th", "tr": "tr", "uk": "ua",
}


def localized_store_url(lang, url):
    """Keep English for unsupported locales and leave mobile stores untouched."""
    if lang not in POKI_PATHS or not url.startswith(ENGLISH_GAMES):
        return url
    return f"https://poki.com/{POKI_PATHS[lang]}/g/{url.removeprefix(ENGLISH_GAMES)}"
