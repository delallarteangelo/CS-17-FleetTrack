from database.db import get_db


def validate_reading(vehicle_id, reading, event_date, fuel_id=None):
    """Compare dated readings across both modules; same-day order is unknown."""
    db = get_db()
    rows = db.execute('''
        SELECT transaction_date AS day, odometer_reading AS reading
        FROM fuel_logs WHERE vehicle_id = ? AND id != ?
        UNION ALL
        SELECT service_date, odometer_reading
        FROM maintenance_records WHERE vehicle_id = ?
    ''', (vehicle_id, fuel_id if fuel_id is not None else -1, vehicle_id)).fetchall()
    lower = max((r['reading'] for r in rows if r['day'] < event_date), default=0)
    upper = min((r['reading'] for r in rows if r['day'] > event_date), default=float('inf'))
    if reading < lower or reading > upper:
        raise ValueError('Odometer conflicts with earlier or later fuel/maintenance readings.')
