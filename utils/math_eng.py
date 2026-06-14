import math

def standard_normal_cdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))

def standard_normal_pdf(x: float) -> float:
    return math.exp(-0.5 * x**2) / math.sqrt(2.0 * math.pi)

def calculate_black_scholes(S: float, K: float, T: float, r: float, sigma: float, option_type: str = "CALL"):
    if T <= 0:
        if option_type == "CALL":
            return max(0.0, S - K), 1.0 if S > K else 0.0, 0.0
        return max(0.0, K - S), -1.0 if K > S else 0.0, 0.0

    sigma = max(0.0001, sigma)
    
    d1 = (math.log(S / K) + (r + 0.5 * sigma**2) * T) / (sigma * math.sqrt(T))
    d2 = d1 - sigma * math.sqrt(T)

    cdf_d1 = standard_normal_cdf(d1)
    cdf_d2 = standard_normal_cdf(d2)
    pdf_d1 = standard_normal_pdf(d1)

    if option_type.upper() == "CALL":
        price = S * cdf_d1 - K * math.exp(-r * T) * cdf_d2
        delta = cdf_d1
    else:
        price = K * math.exp(-r * T) * standard_normal_cdf(-d2) - S * standard_normal_cdf(-d1)
        delta = cdf_d1 - 1.0

    vega = S * math.sqrt(T) * pdf_d1

    return round(price, 4), round(delta, 4), round(vega, 4)