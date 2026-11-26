BODY_NAMES = (
    "Sun",
    "Moon",
    "Mercury",
    "Venus",
    "Mars",
    "Jupiter",
    "Saturn",
    "Uranus",
    "Neptune",
    "Pluto",
)

ZODIAC_SIGNS = (
    "Aries",
    "Taurus",
    "Gemini",
    "Cancer",
    "Leo",
    "Virgo",
    "Libra",
    "Scorpio",
    "Sagittarius",
    "Capricorn",
    "Aquarius",
    "Pisces",
)

MAJOR_ASPECT_NAMES = (
    "conjunction",
    "sextile",
    "square",
    "trine",
    "opposition",
)


# The angle an aspect may sit off its exact target and still be that aspect.
# It is the window the chart itself measures within, so an orb outside it is
# not a measurement this service could have produced.
MAX_ASPECT_ORB = 3.0
