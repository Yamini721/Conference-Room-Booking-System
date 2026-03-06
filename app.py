from flask import Flask, render_template, request, redirect, url_for, flash, Response
from datetime import datetime
import csv
import io

app = Flask(__name__)
app.secret_key = 'super-secret-key' # Required for flash messages

# Mock database for now
# Example format: {'id': 1, 'room': 'Room A', 'date': '2026-03-06', 'time': '10:00', 'user': 'Employee 1'}
bookings = []
rooms = ['Room A', 'Room B', 'Room C']

@app.route('/')
def dashboard():
    now = datetime.now()
    current_date = now.strftime('%Y-%m-%d')
    current_time = now.strftime('%H:%M')
    
    room_status = []
    for room in rooms:
        is_booked = any(b['room'] == room and b['date'] == current_date for b in bookings)
        room_status.append({
            'name': room,
            'status': 'Booked' if is_booked else 'Available'
        })
        
    # Analytics logic
    total_bookings = len(bookings)
    total_rooms = len(rooms)
    
    unique_booked_rooms = len(set(b['room'] for b in bookings))
    available_rooms = total_rooms - unique_booked_rooms
    
    from collections import Counter
    if bookings:
        room_counts = Counter(b['room'] for b in bookings)
        most_used_room = room_counts.most_common(1)[0][0]
    else:
        most_used_room = "N/A"
        
    # Timeline data for today
    timeline_slots = [f"{h:02d}:00" for h in range(9, 18)] # 9 AM to 5 PM
    timeline_data = {room: {} for room in rooms}
    for room in rooms:
        for slot in timeline_slots:
            slot_time = datetime.strptime(f"{current_date} {slot}", "%Y-%m-%d %H:%M")
            slot_booking = None
            for b in bookings:
                if b['room'] == room and b['date'] == current_date:
                    b_time = datetime.strptime(f"{b['date']} {b['time']}", "%Y-%m-%d %H:%M")
                    # Check if booking overlaps with this 1-hour slot
                    slot_end = slot_time.timestamp() + 3600
                    b_end = b_time.timestamp() + 3600
                    if max(slot_time.timestamp(), b_time.timestamp()) < min(slot_end, b_end):
                        slot_booking = b
                        break
            timeline_data[room][slot] = slot_booking
            
    return render_template(
        'index.html', 
        bookings=bookings, 
        rooms=rooms, 
        room_status=room_status,
        total_bookings=total_bookings,
        total_rooms=total_rooms,
        available_rooms=available_rooms,
        most_used_room=most_used_room,
        timeline_slots=timeline_slots,
        timeline_data=timeline_data
    )

@app.route('/book', methods=['GET', 'POST'])
def book_room():
    if request.method == 'POST':
        room = request.form.get('room')
        date = request.form.get('date')
        time = request.form.get('time')
        user = request.form.get('user')
        
        # 1-Hour Overlap Validation
        is_booked = False
        new_time = datetime.strptime(f"{date} {time}", "%Y-%m-%d %H:%M")
        
        for b in bookings:
            if b['room'] == room and b['date'] == date:
                existing_time = datetime.strptime(f"{b['date']} {b['time']}", "%Y-%m-%d %H:%M")
                time_diff_minutes = abs((new_time - existing_time).total_seconds() / 60)
                if time_diff_minutes < 60:
                    is_booked = True
                    break
        
        if is_booked:
            alternatives = []
            for r in rooms:
                if r == room:
                    continue
                r_booked = False
                for b in bookings:
                    if b['room'] == r and b['date'] == date:
                        existing_time = datetime.strptime(f"{b['date']} {b['time']}", "%Y-%m-%d %H:%M")
                        if abs((new_time - existing_time).total_seconds() / 60) < 60:
                            r_booked = True
                            break
                if not r_booked:
                    alternatives.append(r)
            
            error = f"⚠ {room} is already booked at this time."
            return render_template('book.html', rooms=rooms, error=error, alternatives=alternatives)
        else:
            new_id = max([b['id'] for b in bookings] + [0]) + 1
            booking = {
                'id': new_id,
                'room': room,
                'date': date,
                'time': time,
                'user': user
            }
            bookings.append(booking)
            flash('Room booked successfully!', 'success')
            return redirect(url_for('dashboard'))
            
    return render_template('book.html', rooms=rooms)

@app.route('/export')
def export_bookings():
    si = io.StringIO()
    cw = csv.writer(si)
    cw.writerow(['Room', 'Date', 'Time', 'Booked By'])
    for b in bookings:
        cw.writerow([b['room'], b['date'], b['time'], b['user']])
    
    return Response(
        si.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment;filename=report.csv"}
    )

@app.route('/admin')
def admin_panel():
    return render_template('admin.html', bookings=bookings)

@app.route('/admin/delete/<int:booking_id>', methods=['POST'])
def admin_delete(booking_id):
    global bookings
    bookings = [b for b in bookings if b['id'] != booking_id]
    flash('Booking deleted successfully.', 'success')
    return redirect(url_for('admin_panel'))

@app.route('/admin/clear', methods=['POST'])
def admin_clear():
    global bookings
    bookings.clear()
    flash('All bookings have been cleared.', 'success')
    return redirect(url_for('admin_panel'))

import webbrowser
import threading

def open_browser():
    webbrowser.open_new("http://127.0.0.1:5000")

if __name__ == "__main__":
    threading.Timer(1, open_browser).start()
    app.run(debug=True, use_reloader=False)