"""Representative illustrations shared by the price list, categories and cart."""
import re

DEFAULTS = {
    'mayka': 'vest', 'cups': 'cup', 'musor': 'refuse', 'containers': 'container',
    'fasovka': 'flat', 'film': 'stretch', 'tape': 'tape', 'household': 'gloves',
    'bags': 'handle', 'paper': 'napkins', 'kitchen': 'bowls', 'gift': 'gift',
}

# Check specific products before the more general words in their descriptions.
RULES = [
    ('стирк', 'laundry'), ('меш пп|полипропиленовые мешки', 'sack'),
    ('защитная с клейким|пленка защитная', 'stretch'),
    ('дой[ -]?пак', 'pouch'), ('zip[ -]?lock|зип[ -]?лок|слайдер|защелк', 'zip'),
    ('вакуум|курьерский|клапан со скотчем', 'envelope'),
    ('вырубн', 'die'), ('петлев', 'loop'), ('пластиковой ручк', 'handle'),
    ('крафт|пакет бумажный|с кр ручками', 'kraft'), ('фасовочный пакет пнд рул', 'roll'),
    ('хозяйственные сумки', 'tote'),
    ('тортниц', 'cake'), ('ведра', 'bucket'), ('форм[аы] алюмин', 'tray'),
    ('пергамент|лист бумажный', 'parchment'), ('фольг', 'foil'), ('коврик', 'mat'),
    ('тарелки', 'plates'), ('приборы', 'forks'), ('рюмки', 'glasses'),
    ('малярн', 'masking'), ('сезонные', 'spray'), ('туалетн', 'tissue'),
    ('полотенца', 'towels'), ('нержавеющая', 'steel'), ('для кухни', 'board'),
    ('скатерти', 'cloth'), ('для оформления', 'ribbon'), ('сувениры', 'present'),
]


def thumbnail(category, name, group=''):
    text = (name + ' ' + group).lower().replace('ё', 'е')
    for pattern, picture in RULES:
        if re.search(pattern, text):
            return picture
    return DEFAULTS.get(category, 'parcel')
