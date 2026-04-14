from flask import Flask, render_template
from meteo import fetch_forecast, parse_forecast, WeatherEngine, get_current_weather
from datetime import datetime

app = Flask(__name__)

engine = WeatherEngine()

MOMENTS = {
    "🌅 Matin": 8,
    "🌤️ Après-midi": 14,
    "🌇 Soir": 19,
    "🌙 Nuit": 23
}

@app.route("/")
def home():

    data = fetch_forecast()
    days = parse_forecast(data)
    current = get_current_weather()

    return render_template(
        "index.html",
        current=current,
        days=days,
        engine=engine,
        moments=MOMENTS,
        now=datetime.now()
    )

if __name__ == "__main__":
    print("🚀 METEO ENGINE PRO DEMARRE")
    app.run(debug=True)