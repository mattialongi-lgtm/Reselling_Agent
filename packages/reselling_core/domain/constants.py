PRODUCT_FAMILIES: dict[str, str] = {
    "ps5_standard": "PS5 Standard",
    "ps5_digital": "PS5 Digital",
    "ps5_slim_standard": "PS5 Slim Standard",
    "ps5_slim_digital": "PS5 Slim Digital",
    "dualsense": "DualSense Controller",
    "playstation_portal": "PlayStation Portal",
    "ps_vr2": "PlayStation VR2",
    "pulse_headset": "PlayStation Headset / Pulse Elite",
}

DEFAULT_WATCHLIST_QUERIES: list[tuple[str, str]] = [
    ("ps5_standard", "PlayStation 5 console standard disc"),
    ("ps5_digital", "PlayStation 5 digital console"),
    ("ps5_slim_standard", "PlayStation 5 Slim disc console"),
    ("ps5_slim_digital", "PlayStation 5 Slim digital console"),
    ("dualsense", "PlayStation DualSense controller"),
    ("playstation_portal", "PlayStation Portal remote player"),
    ("ps_vr2", "PlayStation VR2 headset"),
    ("pulse_headset", "PlayStation Pulse Elite headset"),
]

REJECT_TERMS = {
    "for parts",
    "spares",
    "broken",
    "faulty",
    "repair",
    "repairs",
    "account",
    "digital account",
    "ban",
    "banned",
    "empty box",
}

