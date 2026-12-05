# Renovated-comp $/sf bands by Memphis ZIP, built from three cross-checked sources:
# smartersquares typical $/sf, realtytrac median est $/sf, Redfin/Resideline median sold.
# Low end is deliberately conservative because 38109 and 38127 are DECLINING fast.
BANDS = {
 "38105": (65,  85),   # downtown-adjacent, thin comps, low confidence
 "38106": (70,  90),
 "38107": (90, 115),
 "38108": (75, 100),
 "38109": (80, 105),
 "38111": (95, 125),
 "38114": (80, 105),
 "38115": (80, 100),
 "38116": (85, 105),
 "38118": (80, 100),
 "38122": (100,125),
 "38126": (75,  95),
 "38127": (70,  90),
 "38128": (85, 105),
}
# YoY change in median sold $/sf. Negative = falling = use the low band.
TREND = {"38109": -19.6, "38127": -30.7}

def ceiling(zipc, sqft, ask):
    lo, hi = BANDS[zipc]
    arv_lo, arv_hi = sqft*lo, sqft*hi
    return (arv_lo, arv_hi,
            round(arv_lo*0.70 - 10000 - ask),
            round(arv_hi*0.70 - 10000 - ask))

def cleared(zipc, sqft, ask):
    """True when even the LOW-band ceiling is positive."""
    return ceiling(zipc, sqft, ask)[2] > 0
