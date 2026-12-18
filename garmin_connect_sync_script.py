import json
import os
from datetime import datetime, timedelta
from garminconnect import Garmin

def format_duration(seconds):
    """แปลงวินาทีเป็นรูปแบบ MM:SS หรือ H:MM:SS"""
    if not seconds:
        return ""
    sec = int(round(seconds))
    h = sec // 3600
    m = (sec % 3600) // 60
    s = sec % 60
    if h > 0:
        return f"{h}:{m:02d}:{s:02d}"
    return f"{m}:{s:02d}"

def calc_pace(distance_km, duration_sec):
    """คำนวณ Pace (นาที:วินาที ต่อ กม.)"""
    if not distance_km or distance_km <= 0 or not duration_sec or duration_sec <= 0:
        return ""
    sec_per_km = duration_sec / distance_km
    m = int(sec_per_km // 60)
    s = int(round(sec_per_km % 60))
    return f"{m}:{s:02d}"

def main():
    email = os.environ.get("GARMIN_EMAIL", "").strip()
    password = os.environ.get("GARMIN_PASSWORD", "").strip()

    if not email or not password:
        raise ValueError("กรุณาตั้งค่า GARMIN_EMAIL และ GARMIN_PASSWORD ใน GitHub Secrets")

    print("กำลังเข้าสู่ระบบ Garmin Connect...")
    client = Garmin(email, password)
    client.login()

    today_str = datetime.now().strftime("%Y-%m-%d")
    runs = []
    strength_logs = []

    # 1. ดึงกิจกรรมล่าสุด 30 รายการ
    print("กำลังดึงรายการกิจกรรม...")
    activities = client.get_activities(0, 30)
    for act in activities:
        act_id = str(act.get("activityId", ""))
        act_type_key = (act.get("activityType") or {}).get("typeKey", "").lower()
        date_str = (act.get("startTimeLocal") or "")[:10] or today_str
        title = act.get("activityName") or act_type_key or "กิจกรรม Garmin"
        distance_km = round((act.get("distance") or 0) / 1000.0, 2)
        duration_sec = act.get("duration") or 0
        duration_str = format_duration(duration_sec)
        avg_hr = int(round(act.get("averageHR") or 0))
        max_hr = int(round(act.get("maxHR") or 0))
        calories = int(round(act.get("calories") or 0))

        if "run" in act_type_key or "treadmill" in act_type_key or "trail" in act_type_key:
            runs.append({
                "id": f"gc_run_{act_id}",
                "date": date_str,
                "title": title,
                "distanceKm": distance_km,
                "durationStr": duration_str,
                "paceStr": calc_pace(distance_km, duration_sec),
                "avgHr": avg_hr,
                "maxHr": max_hr,
                "calories": calories,
                "notes": "ซิงค์อัตโนมัติจาก Garmin Connect"
            })
        elif "strength" in act_type_key or "fitness" in act_type_key or "weight" in act_type_key:
            strength_logs.append({
                "id": f"gc_str_{act_id}",
                "date": date_str,
                "title": title,
                "durationStr": duration_str,
                "calories": calories,
                "avgHr": avg_hr,
                "maxHr": max_hr,
                "muscleGroup": "ทั่วร่างกาย (Full Body)",
                "notes": "ซิงค์อัตโนมัติจาก Garmin Connect"
            })

    # 2. ดึงข้อมูลการนอนหลับ & ความพร้อมวันนี้
    print("กำลังดึงข้อมูลการนอนและ Body Battery...")
    recovery = {
        "sleepHours": 6.0,
        "sleepText": "6 ชม. 0 น.",
        "sleepScore": 70,
        "bodyBattery": 60,
        "readiness": 68
    }

    try:
        sleep_data = client.get_sleep_data(today_str)
        daily_sleep = sleep_data.get("dailySleepDTO") or {}
        sleep_sec = daily_sleep.get("sleepTimeSeconds") or 0
        if sleep_sec > 0:
            hrs = int(sleep_sec // 3600)
            mins = int((sleep_sec % 3600) // 60)
            recovery["sleepHours"] = round(sleep_sec / 3600.0, 1)
            recovery["sleepText"] = f"{hrs} ชม. {mins} น."
        sleep_scores = (daily_sleep.get("sleepScores") or {}).get("overall") or {}
        if sleep_scores.get("value"):
            recovery["sleepScore"] = int(sleep_scores["value"])
    except Exception as e:
        print(f"ไม่สามารถดึงข้อมูลการนอนได้: {e}")

    try:
        bb_data = client.get_body_battery(today_str, today_str)
        if isinstance(bb_data, list) and len(bb_data) > 0:
            # ดึงค่าชาร์จล่าสุดหรือสูงสุดของวัน
            bb_vals = bb_data[0].get("bodyBatteryValuesArray") or []
            if bb_vals:
                latest_bb = [v[1] for v in bb_vals if v and len(v) > 1 and v[1] is not None]
                if latest_bb:
                    recovery["bodyBattery"] = int(latest_bb[-1])
    except Exception as e:
        print(f"ไม่สามารถดึงข้อมูล Body Battery ได้: {e}")

    # คำนวณ Readiness เบื้องต้น
    recovery["readiness"] = int(round((recovery["sleepScore"] * 0.55) + (recovery["bodyBattery"] * 0.45)))

    output = {
        "updatedAt": datetime.now().isoformat(),
        "runs": runs,
        "strengthLogs": strength_logs,
        "recovery": recovery
    }

    with open("garmin-sync.json", "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"สำเร็จ! บันทึก garmin-sync.json (วิ่ง {len(runs)} รายการ, เวท {len(strength_logs)} รายการ)")

if __name__ == "__main__":
    main()