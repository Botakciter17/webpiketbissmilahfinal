# app.py
from flask import Flask, render_template, request, redirect, session
import json
import os
from datetime import datetime, date, timedelta

app = Flask(__name__)
app.secret_key = 'secret_key_123'

# Load or initialize data.json
data_file = 'data.json'
if os.path.exists(data_file):
    with open(data_file, 'r') as f:
        data = json.load(f)
else:
    data = {}
    with open(data_file, 'w') as f:
        json.dump(data, f)

# Initialize missing keys
data.setdefault('umum_offset', 0)
data.setdefault('ngepel_offset', 0)
data.setdefault('jurnal_offset', 0)

def count_umum_days(start_date, end_date):
    count = 0
    current = start_date
    while current < end_date:
        if current.weekday() in [0, 2]:  # Senin, Rabu
            count += 1
        current += timedelta(days=1)
    return count

def count_kejuruan_days(start_date, end_date):
    count = 0
    current = start_date
    while current < end_date:
        if current.weekday() in [1, 4, 5]:  # Selasa, Jumat, Sabtu
            count += 1
        current += timedelta(days=1)
    return count

@app.route('/')
def index():
    today = datetime.today()
    weekday = today.weekday()
    start_date = date(2024, 1, 1)
    umum_count = count_umum_days(start_date, today.date())
    effective_umum = umum_count + data['umum_offset']
    kejuruan_count = count_kejuruan_days(start_date, today.date())
    effective_kejuruan = kejuruan_count + data['jurnal_offset']
    effective_ngepel = kejuruan_count + data['ngepel_offset']
    jurnal_ke = (effective_kejuruan % 20) + 1
    person_kecil = 21 - jurnal_ke
    person_besar = 41 - jurnal_ke
    ngepel_ke = (effective_ngepel % 10) + 1

    hari_names = ['Senin', 'Selasa', 'Rabu', 'Kamis', 'Jumat', 'Sabtu', 'Minggu']
    hari = hari_names[weekday]
    tanggal = today.strftime('%Y-%m-%d')

    if weekday in [3, 6]:  # Kamis or Minggu
        jenis = 'libur'
        context = {'jenis': jenis, 'hari': hari, 'tanggal': tanggal}
    elif weekday in [0, 2]:  # Senin or Rabu
        jenis = 'umum'
        start = 1 + (effective_umum * 2 % 40)
        grup = [((start + i - 1) % 40) + 1 for i in range(5)]
        ambil = grup[0]
        balikin = grup[1]
        nyapu = grup[2:]
        context = {
            'jenis': jenis,
            'ambil': ambil,
            'balikin': balikin,
            'nyapu': nyapu,
            'hari': hari,
            'tanggal': tanggal
        }
    else:  # Selasa, Jumat, Sabtu
        jenis = 'kejuruan'
        absen_kecil = list(range(1, 21))
        absen_besar = list(range(21, 41))
        ngepel_kecil_base = [2 * ngepel_ke - 1, 2 * ngepel_ke]
        ngepel_besar = [20 + 2 * ngepel_ke - 1, 20 + 2 * ngepel_ke]
        
        if weekday == 1:  # Selasa
            ambil = person_besar
            balikin = person_kecil
        else:  # Jumat or Sabtu
            ambil = person_kecil
            balikin = person_besar
        
        if weekday == 5:  # Sabtu
            ngepel_kecil = []
            nyapu_kecil = absen_kecil
            note_kecil = "Ikut aturan Pak Andre"
        else:
            ngepel_kecil = ngepel_kecil_base
            nyapu_kecil = [a for a in absen_kecil if a not in ngepel_kecil]
            note_kecil = None
        
        nyapu_besar = [a for a in absen_besar if a not in ngepel_besar]
        
        context = {
            'jenis': jenis,
            'ambil': ambil,
            'balikin': balikin,
            'ngepel_kecil': ngepel_kecil,
            'nyapu_kecil': nyapu_kecil,
            'ngepel_besar': ngepel_besar,
            'nyapu_besar': nyapu_besar,
            'note_kecil': note_kecil,
            'hari': hari,
            'tanggal': tanggal
        }

    return render_template('index.html', **context)

@app.route('/admin', methods=['GET', 'POST'])
def admin():
    error = None
    if 'authenticated' not in session:
        if request.method == 'POST':
            if request.form.get('password') == 'admin123':
                session['authenticated'] = True
                return redirect('/admin')
            else:
                error = 'Password salah!'
        return render_template('admin.html', authenticated=False, error=error)
    else:
        if request.method == 'POST':
            action = request.form.get('action')
            today = datetime.today()
            start_date = date(2024, 1, 1)
            umum_count = count_umum_days(start_date, today.date())
            kejuruan_count = count_kejuruan_days(start_date, today.date())
            if action == 'advance':
                data['umum_offset'] += 1
            elif action == 'reset':
                data['umum_offset'] = -umum_count
                data['ngepel_offset'] = -kejuruan_count
                data['jurnal_offset'] = -kejuruan_count
            with open(data_file, 'w') as f:
                json.dump(data, f)
            return redirect('/')
        elif request.method == 'GET' and request.args.get('logout'):
            session.pop('authenticated', None)
            return redirect('/admin')
        return render_template('admin.html', authenticated=True)

if __name__ == '__main__':
    app.run(host='localhost', port=8000)