from flask import Flask, request, render_template_string

app = Flask(__name__)

fuel_logs = []

HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>Fuel Log</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
        body {
            font-family: Arial, sans-serif;
            background: #f4f4f4;
            padding: 20px;
        }

        .container {
            max-width: 900px;
            margin: auto;
            background: white;
            padding: 20px;
            border-radius: 8px;
        }

        input {
            padding: 10px;
            margin: 5px;
        }

        button {
            background: #2563eb;
            color: white;
            padding: 12px 20px;
            border: none;
            cursor: pointer;
        }

        table {
            width: 100%;
            border-collapse: collapse;
            margin-top: 20px;
        }

        th, td {
            padding: 10px;
            border: 1px solid #ddd;
            text-align: left;
        }

        th {
            background: #2563eb;
            color: white;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>FleetTrack Fuel Log</h1>
        <h2>Add Fuel Record</h2>

        <form method="POST">
            <input name="vehicle" placeholder="Vehicle Name" required>
            <input type="date" name="date" required>
            <input type="number" name="odometer"
                   placeholder="Odometer" required>
            <input type="number" step="0.01" name="liters"
                   placeholder="Fuel Liters" required>
            <input type="number" step="0.01" name="price"
                   placeholder="Price per Liter" required>
            <button type="submit">Add Record</button>
        </form>

        <h2>Fuel Records</h2>

        <table>
            <tr>
                <th>Vehicle</th>
                <th>Date</th>
                <th>Odometer</th>
                <th>Liters</th>
                <th>Price</th>
                <th>Total Cost</th>
            </tr>

            {% for log in logs %}
            <tr>
                <td>{{ log.vehicle }}</td>
                <td>{{ log.date }}</td>
                <td>{{ log.odometer }}</td>
                <td>{{ log.liters }}</td>
                <td>{{ log.price }}</td>
                <td>{{ log.total }}</td>
            </tr>
            {% endfor %}
        </table>

        <h3>Total Expense: PHP {{ total }}</h3>
    </div>
</body>
</html>
"""


@app.route("/", methods=["GET", "POST"])
def fuel_log():
    if request.method == "POST":
        vehicle = request.form["vehicle"]
        date = request.form["date"]
        odometer = float(request.form["odometer"])
        liters = float(request.form["liters"])
        price = float(request.form["price"])

        total = liters * price

        fuel_logs.append({
            "vehicle": vehicle,
            "date": date,
            "odometer": odometer,
            "liters": liters,
            "price": price,
            "total": total
        })

    total_expense = sum(log["total"] for log in fuel_logs)

    return render_template_string(
        HTML,
        logs=fuel_logs,
        total=total_expense
    )


if __name__ == "__main__":
    app.run(port=5002)