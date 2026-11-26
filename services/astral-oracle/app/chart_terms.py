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


# The exact angle each major aspect joins its two bodies at. The chart
# measures its aspects at these angles, so a reported aspect has to join two
# bodies that really sit this far apart in the chart it claims to carry.
MAJOR_ASPECT_ANGLES = {
    "conjunction": 0.0,
    "sextile": 60.0,
    "square": 90.0,
    "trine": 120.0,
    "opposition": 180.0,
}