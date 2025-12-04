"""CSS Generator Module"""


def parse_font_weight(filename: str) -> int:
    """Infer font weight from the filename."""
    name = filename.lower()

    # Mapping table for font weights
    weight_map = {
        "thin": 100,
        "hairline": 100,
        "extralight": 200,
        "extra-light": 200,
        "light": 300,
        "regular": 400,
        "normal": 400,
        "medium": 500,
        "semibold": 600,
        "semi-bold": 600,
        "bold": 700,
        "extrabold": 800,
        "extra-bold": 800,
        "black": 900,
        "heavy": 900,
    }

    for key, weight in weight_map.items():
        if key in name:
            return weight

    return 400  # Default weight


def generate_font_face_css(font_family: str, filename: str) -> str:
    """
    Generate and return the @font-face CSS rule.
    """
    weight = parse_font_weight(filename)
    style = "italic" if "italic" in filename.lower() else "normal"

    css = f"""@font-face {{
    font-family: '{font_family}';
    src: url('./{filename}') format('woff2');
    font-weight: {weight};
    font-style: {style};
    font-display: swap;
}}
"""
    return css
