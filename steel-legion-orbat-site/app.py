from flask import Flask, render_template, jsonify, request, abort
import sqlite3
import os
from datetime import datetime
from functools import wraps

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'orbat.db')

app = Flask(__name__)

# Development convenience: default token when ORBAT_API_TOKEN not set
if not os.environ.get('ORBAT_API_TOKEN'):
    os.environ['ORBAT_API_TOKEN'] = '101romeo'

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def require_token(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        # Hardcoded admin token (dev). Accepts '101romeo' or 'Bearer 101romeo'.
        token = os.environ.get('ORBAT_API_TOKEN') or '101romeo'
        provided_raw = request.headers.get('Authorization') or request.args.get('token')
        provided = None
        if provided_raw:
            # normalize possible 'Bearer ' prefix and whitespace
            provided = provided_raw.strip()
            if provided.lower().startswith('bearer '):
                provided = provided[7:].strip()
        if provided != token:
            return jsonify({'status': 'error', 'message': 'forbidden'}), 403
        return func(*args, **kwargs)
    return wrapper

def get_orbat():
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute('SELECT id, name, role, parent_id, group_name, placed_at, rank, specialisations, profile FROM units')
    rows = cur.fetchall()
    conn.close()
    # Convert rows to list of dicts
    result = []
    for r in rows:
        d = dict(r)
        # Ensure placed_at is JSON-serializable (string or null)
        if d.get('placed_at'):
            d['placed_at'] = d['placed_at']
        result.append(d)
    return result


@app.route('/trainings')
def list_trainings():
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute('SELECT id, name, description FROM trainings')
    rows = cur.fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@app.route('/trainings/add', methods=['POST'])
@require_token
def add_training():
    data = request.get_json(silent=True)
    if not data or not data.get('name'):
        return jsonify({'status':'error','message':'name required'}),400
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute('INSERT INTO trainings (name, description) VALUES (?, ?)', (data.get('name'), data.get('description')))
        conn.commit()
    except Exception as e:
        conn.close()
        return jsonify({'status':'error','message':str(e)}),500
    conn.close()
    return jsonify({'status':'success'})


@app.route('/trainings/assign', methods=['POST'])
@require_token
def assign_training():
    data = request.get_json(silent=True)
    if not data or not data.get('member_id') or not data.get('training_id'):
        return jsonify({'status':'error','message':'member_id and training_id required'}),400
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute('INSERT OR REPLACE INTO member_trainings (member_id, training_id, completed_at) VALUES (?, ?, ?)',
                (data.get('member_id'), data.get('training_id'), data.get('completed_at')))
    conn.commit()
    conn.close()
    return jsonify({'status':'success'})


@app.route('/ranks')
def list_ranks():
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute('SELECT id, name, precedence FROM ranks ORDER BY precedence DESC')
    rows = cur.fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@app.route('/ranks/add', methods=['POST'])
@require_token
def add_rank():
    data = request.get_json(silent=True)
    if not data or not data.get('name'):
        return jsonify({'status':'error','message':'name required'}),400
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute('INSERT INTO ranks (name, precedence) VALUES (?, ?)', (data.get('name'), data.get('precedence') or 0))
        conn.commit()
    except Exception as e:
        conn.close()
        return jsonify({'status':'error','message':str(e)}),500
    conn.close()
    return jsonify({'status':'success'})


@app.route('/roles')
def list_roles():
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute('SELECT id, name, description FROM roles')
    rows = cur.fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@app.route('/roles/add', methods=['POST'])
@require_token
def add_role():
    data = request.get_json(silent=True)
    if not data or not data.get('name'):
        return jsonify({'status':'error','message':'name required'}),400
    name = data.get('name')
    desc = data.get('description')
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute('INSERT INTO roles (name, description) VALUES (?, ?)', (name, desc))
        conn.commit()
    except Exception as e:
        conn.close()
        return jsonify({'status':'error','message': str(e)}), 500
    conn.close()
    return jsonify({'status':'success'})


@app.route('/roles/delete/<int:role_id>', methods=['POST'])
@require_token
def delete_role(role_id):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute('DELETE FROM roles WHERE id = ?', (role_id,))
    conn.commit()
    conn.close()
    return jsonify({'status':'success'})


@app.route('/trainings/delete/<int:training_id>', methods=['POST'])
@require_token
def delete_training(training_id):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute('DELETE FROM trainings WHERE id = ?', (training_id,))
    conn.commit()
    conn.close()
    return jsonify({'status':'success'})


@app.route('/ranks/delete/<int:rank_id>', methods=['POST'])
@require_token
def delete_rank(rank_id):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute('DELETE FROM ranks WHERE id = ?', (rank_id,))
    conn.commit()
    conn.close()
    return jsonify({'status':'success'})

@app.route('/')
def home():
    return render_template('index.html')


@app.route('/admin')
def admin_ui():
    return render_template('admin.html')


@app.route('/people')
def people_ui():
    # Public people listing page; client-side will fetch /orbat for data
    return render_template('people.html')


@app.route('/admin/ping')
@require_token
def admin_ping():
    return jsonify({'status': 'ok'})


# Temporary debug endpoint to inspect token handling (dev only)
@app.route('/admin/debug')
def admin_debug():
    token = os.environ.get('ORBAT_API_TOKEN')
    provided = request.headers.get('Authorization') or request.args.get('token')
    return jsonify({'server_token': token, 'provided': provided})


@app.route('/member/<int:member_id>')
def member_ui(member_id):
    return render_template('member.html')

@app.route('/orbat')
def orbat():
    return jsonify({'members': get_orbat()})


@app.route('/orbat/add', methods=['POST'])
def add_unit():
    token = os.environ.get('ORBAT_API_TOKEN')
    provided = request.headers.get('Authorization') or request.args.get('token')
    if token and provided != token:
        return jsonify({'status': 'error', 'message': 'forbidden'}), 403

    data = request.get_json(silent=True)
    if not data:
        return jsonify({'status': 'error', 'message': 'No JSON payload provided'}), 400

    name = data.get('name')
    role = data.get('role')
    parent_id = data.get('parent_id')
    group_name = data.get('group_name')
    placed_at = data.get('placed_at') or datetime.utcnow().isoformat()

    try:
        # server-side validation: prevent self-parenting
        if parent_id is not None:
            try:
                pid = int(parent_id)
                # no id yet for inserted unit, so no self check here, but ensure parent exists
                conn = get_db_connection()
                cur = conn.cursor()
                cur.execute('SELECT id FROM units WHERE id = ?', (pid,))
                if not cur.fetchone():
                    conn.close()
                    return jsonify({'status':'error','message':'parent_id not found'}),400
                conn.close()
            except ValueError:
                return jsonify({'status':'error','message':'invalid parent_id'}),400

        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute('INSERT INTO units (name, role, parent_id, group_name, placed_at) VALUES (?, ?, ?, ?, ?)',
                    (name, role, parent_id, group_name, placed_at))
        conn.commit()
        conn.close()
        return jsonify({'status': 'success'})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/orbat/update', methods=['POST'])
def update_orbat():
    # Basic token check from environment
    token = os.environ.get('ORBAT_API_TOKEN')
    provided = request.headers.get('Authorization') or request.args.get('token')
    if token and provided != token:
        return jsonify({'status': 'error', 'message': 'forbidden'}), 403

    data = request.get_json(silent=True)
    if not data:
        return jsonify({'status': 'error', 'message': 'No JSON payload provided'}), 400

    # This endpoint replaces table contents. Expects objects with name, role, parent_id, group_name, placed_at
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute('DELETE FROM units')
        for u in data:
            cur.execute('INSERT INTO units (name, role, parent_id, group_name, placed_at) VALUES (?, ?, ?, ?, ?)',
                        (u.get('name'), u.get('role'), u.get('parent_id'), u.get('group_name'), u.get('placed_at')))
        conn.commit()
        conn.close()
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

    return jsonify({'status': 'success'})


@app.route('/orbat/member/<int:member_id>')
def get_member(member_id):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute('SELECT * FROM units WHERE id = ?', (member_id,))
    row = cur.fetchone()
    if not row:
        conn.close()
        return jsonify({'status': 'error', 'message': 'Not found'}), 404
    member = dict(row)
    # trainings with completion
    cur.execute('SELECT t.id, t.name, t.description, mt.completed_at FROM trainings t LEFT JOIN member_trainings mt ON t.id = mt.training_id AND mt.member_id = ?', (member_id,))
    trainings = []
    for t in cur.fetchall():
        trainings.append({'id': t[0], 'name': t[1], 'description': t[2], 'completed_at': t[3]})
    conn.close()
    member['trainings'] = trainings
    return jsonify(member)


@app.route('/orbat/delete/<int:member_id>', methods=['POST'])
@require_token
def delete_member(member_id):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute('DELETE FROM units WHERE id = ?', (member_id,))
    conn.commit()
    conn.close()
    return jsonify({'status': 'success'})


@app.route('/orbat/edit/<int:member_id>', methods=['POST'])
@require_token
def edit_member(member_id):
    data = request.get_json(silent=True)
    if not data:
        return jsonify({'status': 'error', 'message': 'No JSON provided'}), 400
    fields = ['name', 'role', 'parent_id', 'group_name', 'placed_at', 'specialisations', 'profile']
    updates = {k: data.get(k) for k in fields if k in data}
    if not updates:
        return jsonify({'status': 'error', 'message': 'No updatable fields provided'}), 400
    # Validate parent_id isn't self
    if 'parent_id' in updates and updates.get('parent_id') is not None:
        try:
            pid = int(updates.get('parent_id'))
            if pid == int(member_id):
                return jsonify({'status':'error','message':'parent_id cannot be same as member id'}),400
            # ensure parent exists
            conn = get_db_connection()
            cur = conn.cursor()
            cur.execute('SELECT id FROM units WHERE id = ?', (pid,))
            if not cur.fetchone():
                conn.close()
                return jsonify({'status':'error','message':'parent_id not found'}),400
            conn.close()
        except ValueError:
            return jsonify({'status':'error','message':'invalid parent_id'}),400
    set_clause = ','.join([f"{k} = ?" for k in updates.keys()])
    params = list(updates.values()) + [member_id]
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(f'UPDATE units SET {set_clause} WHERE id = ?', params)
    # update trainings if provided
    if 'trainings' in data and isinstance(data.get('trainings'), list):
        # clear existing
        cur.execute('DELETE FROM member_trainings WHERE member_id = ?', (member_id,))
        # insert provided trainings with completed_at as now
        now = datetime.utcnow().isoformat()
        for tid in data.get('trainings'):
            try:
                cur.execute('INSERT INTO member_trainings (member_id, training_id, completed_at) VALUES (?, ?, ?)', (member_id, tid, now))
            except Exception:
                pass
    conn.commit()
    conn.close()
    return jsonify({'status': 'success'})


@app.route('/orbat/assign', methods=['POST'])
@require_token
def assign_member():
    data = request.get_json(silent=True)
    if not data:
        return jsonify({'status': 'error', 'message': 'No JSON provided'}), 400
    # Support bulk operations: either member_id or ids[] can be provided
    member_id = data.get('member_id')
    ids = data.get('ids')
    parent_id = data.get('parent_id') if 'parent_id' in data else None
    role = data.get('role') if 'role' in data else None

    if not member_id and not ids:
        return jsonify({'status': 'error', 'message': 'member_id or ids required'}), 400

    conn = get_db_connection()
    cur = conn.cursor()

    # validate parent exists if provided
    if parent_id is not None:
        try:
            pid = int(parent_id)
        except (ValueError, TypeError):
            conn.close()
            return jsonify({'status':'error','message':'invalid parent_id'}),400
        cur.execute('SELECT id FROM units WHERE id = ?', (pid,))
        if not cur.fetchone():
            conn.close()
            return jsonify({'status':'error','message':'parent_id not found'}),400

    def apply_update(mid):
        # prevent self-parenting
        if parent_id is not None:
            try:
                if int(parent_id) == int(mid):
                    return (False, 'parent_id cannot be same as member id')
            except ValueError:
                return (False, 'invalid parent_id')
            cur.execute('UPDATE units SET parent_id = ? WHERE id = ?', (parent_id, mid))
        if role is not None:
            cur.execute('UPDATE units SET role = ? WHERE id = ?', (role, mid))
        return (True, None)

    try:
        if ids:
            for mid in ids:
                ok, msg = apply_update(mid)
                if not ok:
                    conn.close()
                    return jsonify({'status':'error','message': msg}),400
        else:
            ok, msg = apply_update(member_id)
            if not ok:
                conn.close()
                return jsonify({'status':'error','message': msg}),400
        conn.commit()
        conn.close()
        return jsonify({'status': 'success'})
    except Exception as e:
        conn.close()
        return jsonify({'status':'error','message': str(e)}),500


@app.route('/orbat/promote', methods=['POST'])
@require_token
def promote_member():
    data = request.get_json(silent=True)
    if not data:
        return jsonify({'status': 'error', 'message': 'No JSON provided'}), 400
    # Support bulk promotion to a rank or role
    member_id = data.get('member_id')
    ids = data.get('ids')
    new_role = data.get('new_role') or data.get('role')
    rank = data.get('rank')

    if not member_id and not ids:
        return jsonify({'status': 'error', 'message': 'member_id or ids required'}), 400

    conn = get_db_connection()
    cur = conn.cursor()
    try:
        if ids:
            for mid in ids:
                if new_role:
                    cur.execute('UPDATE units SET role = ? WHERE id = ?', (new_role, mid))
                if rank is not None:
                    cur.execute('UPDATE units SET rank = ? WHERE id = ?', (rank, mid))
        else:
            if new_role:
                cur.execute('UPDATE units SET role = ? WHERE id = ?', (new_role, member_id))
            if rank is not None:
                cur.execute('UPDATE units SET rank = ? WHERE id = ?', (rank, member_id))
        conn.commit()
        conn.close()
        return jsonify({'status': 'success'})
    except Exception as e:
        conn.close()
        return jsonify({'status':'error','message': str(e)}),500


if __name__ == '__main__':
    # Allow configuring host/port via environment
    host = os.environ.get('FLASK_HOST', '127.0.0.1')
    port = int(os.environ.get('FLASK_PORT', 5000))
    app.run(host=host, port=port, debug=True)
