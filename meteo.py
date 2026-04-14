import requests
from collections import defaultdict
from datetime import datetime
import math

# =========================================================
# CONFIG
# =========================================================

API_KEY = "ed23ec92b5323676738c23aad1efb004"
CITY = "Rochefort,FR"

FORECAST_URL = f"http://api.openweathermap.org/data/2.5/forecast?q={CITY}&appid={API_KEY}&units=metric"
CURRENT_URL = f"http://api.openweathermap.org/data/2.5/weather?q={CITY}&appid={API_KEY}&units=metric"


# =========================================================
# FETCH DATA
# =========================================================

def fetch_forecast():
    return requests.get(FORECAST_URL).json()

def fetch_current():
    return requests.get(CURRENT_URL).json()


# =========================================================
# PARSER
# =========================================================

def parse_forecast(data):
    days = defaultdict(list)

    for item in data["list"]:
        dt = item["dt_txt"]
        date = dt.split(" ")[0]
        hour = int(dt.split(" ")[1].split(":")[0])

        days[date].append({
            "hour": hour,
            "temp": item["main"]["temp"],
            "pressure": item["main"]["pressure"],
            "humidity": item["main"]["humidity"],
            "wind": item["wind"]["speed"] * 3.6,
            "clouds": item["clouds"]["all"]
        })

    return days


# =========================================================
# METEO ACTUELLE
# =========================================================

def get_current_weather():
    data = fetch_current()

    return {
        "temp": data["main"]["temp"],
        "pressure": data["main"]["pressure"],
        "humidity": data["main"]["humidity"],
        "wind": data["wind"]["speed"] * 3.6,
        "clouds": data["clouds"]["all"],
        "description": data["weather"][0]["description"]
    }


# =========================================================
# CERCEAU METEO (IA SIMPLE)
# =========================================================

class WeatherEngine:

    # -------------------------
    # SAISON (important orages)
    # -------------------------
    def season_factor(self, month):
        if month in [6, 7, 8]:
            return 1.3   # été = + orages
        if month in [11, 12, 1]:
            return 0.7   # hiver = moins orages
        return 1.0


    # -------------------------
    # VENT
    # -------------------------
    def wind_level(self, w):
        if w < 10:
            return "Faible"
        elif w < 25:
            return "Modéré"
        return "Fort"


    # -------------------------
    # TENDANCE PRESSION
    # -------------------------
    def pressure_trend(self, data):
        return data[-1]["pressure"] - data[0]["pressure"]


    # -------------------------
    # FRONT METEO (simplifié)
    # -------------------------
    def detect_front(self, trend):
        if trend <= -5:
            return "Dépression 🌧️"
        elif trend >= 5:
            return "Anticyclone ☀️"
        return "Neutre ➖"


    # ========================================================
    # PROBABILITE DE PLUIE (TRÈS AMÉLIORÉE)
    # ========================================================

    def rain_probability(self, d, trend_p):

        cloud = d["clouds"]
        humidity = d["humidity"]
        pressure = d["pressure"]
        wind = d["wind"]

        # base nuages (TRÈS important)
        score = cloud * 0.45

        # humidité
        score += humidity * 0.35

        # pression basse = pluie
        score += max(0, (1015 - pressure)) * 3.2

        # vent (instabilité)
        score += wind * 0.25

        # tendance pression
        if trend_p < -3:
            score += 12
        if trend_p < -6:
            score += 20

        # NORMALISATION NON LINÉAIRE (important)
        prob = 100 * (1 - math.exp(-score / 80))

        return max(0, min(100, round(prob)))


    # ========================================================
    # ORAGE (BEAUCOUP PLUS PRECIS)
    # ========================================================

    def storm_probability(self, d, trend_p, month):

        season = self.season_factor(month)

        instability = 0

        instability += (d["humidity"] - 60) * 0.6
        instability += (d["clouds"] - 50) * 0.4
        instability += max(0, (1010 - d["pressure"])) * 2.5
        instability += d["wind"] * 0.3

        if trend_p < -4:
            instability += 10
        if trend_p < -7:
            instability += 20

        # chaleur + humidité = orage
        if d["temp"] > 26 and d["humidity"] > 70:
            instability += 15

        instability *= season

        storm = 100 * (1 - math.exp(-instability / 90))

        return max(0, min(100, round(storm)))


    # -------------------------
    # BROUILLARD
    # -------------------------
    def fog_probability(self, d):
        if d["humidity"] > 90 and d["wind"] < 8:
            return 80
        if d["humidity"] > 85:
            return 55
        return 10


    # ========================================================
    # CLASSIFICATION INTELLIGENTE
    # ========================================================

    def classify(self, d, rain, storm):

        if storm > 70:
            return "🌩️ Orage fort"

        if rain > 80:
            return "🌧️ Pluie forte"

        if rain > 50:
            return "🌦️ Averse"

        if d["wind"] > 40:
            return "💨 Vent fort"

        if d["clouds"] > 80:
            return "☁️ Très nuageux"

        if d["clouds"] < 20 and rain < 20:
            return "☀️ Dégagé"

        if rain > 25:
            return "🌥️ Instable"

        return "🌤️ Variable"


# =========================================================
# AFFICHAGE
# =========================================================

def display(days):

    engine = WeatherEngine()
    now = datetime.now()

    moments = {
        "🌅 Matin": 7,
        "🌤️ Après-midi": 14,
        "🌇 Soir": 19,
        "🌙 Nuit": 23
    }

    current = get_current_weather()

    print("\n🟢 MÉTÉO ACTUELLE -", CITY)
    print(f"🌡️ Temp : {round(current['temp'])}°C")
    print(f"💨 Vent : {round(current['wind'])} km/h")
    print(f"📉 Pression : {current['pressure']} hPa")
    print(f"☁️ Nuages : {current['clouds']}%")
    print(f"💧 Humidité : {current['humidity']}%")
    print(f"📖 État : {current['description']}")

    print("\n🌦️ PRÉVISIONS 5 JOURS -", CITY)

    for day, data in days.items():

        print("\n" + "=" * 60)
        print("📅", day)

        trend = engine.pressure_trend(data)
        front = engine.detect_front(trend)

        print("Front:", front)

        month = int(day.split("-")[1])

        for label, hour in moments.items():

            closest = min(data, key=lambda x: abs(x["hour"] - hour))

            rain = engine.rain_probability(closest, trend)
            storm = engine.storm_probability(closest, trend, month)
            fog = engine.fog_probability(closest)

            print(f"\n{label}")
            print(f"🌡️ {round(closest['temp'])}°C")
            print(f"💨 {round(closest['wind'])} km/h ({engine.wind_level(closest['wind'])})")
            print(f"📉 {closest['pressure']} hPa")
            print(f"☁️ {closest['clouds']}%")
            print(f"🌧️ pluie {rain}%")
            print(f"🌩️ orage {storm}%")
            print(f"🌫️ brouillard {fog}%")
            print(f"🧠 engine.classify(closest, rain, storm)")


# =========================================================
# MAIN
# =========================================================

if __name__ == "__main__":
    data = fetch_forecast()
    days = parse_forecast(data)
    display(days)