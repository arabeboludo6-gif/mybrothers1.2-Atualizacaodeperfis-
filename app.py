from flask import Flask, render_template, request, redirect, send_from_directory
import os, json
from datetime import datetime

app = Flask(__name__, template_folder='.')

POSTS_FILE = 'posts.json'
USERS_FILE = 'users.json'
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

# Cria a pasta uploads se não existir
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# ------------------ Funções utilitárias ------------------

def load_json(path):
    if not os.path.exists(path):
        return []
    with open(path, 'r', encoding='utf-8') as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return []

def save_json(path, data):
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def get_current_user():
    users = load_json(USERS_FILE)
    return users[0] if users else None

# ------------------ Rotas ------------------

@app.route('/')
def index():
    user = get_current_user()
    if not user:
        return render_template('create_user.html')

    posts = load_json(POSTS_FILE)
    return render_template('index.html', posts=reversed(posts), user=user)

@app.route('/create_user', methods=['POST'])
def create_user():
    name = request.form.get('name')
    bio = request.form.get('bio')
    photo = request.files.get('photo')

    user_data = {"name": name, "photo": None, "bio": bio}

    if photo and allowed_file(photo.filename):
        filename = f"user_{datetime.now().strftime('%Y%m%d%H%M%S')}_{photo.filename}"
        photo.save(os.path.join(UPLOAD_FOLDER, filename))
        user_data["photo"] = filename

    save_json(USERS_FILE, [user_data])
    return redirect('/')

@app.route('/post', methods=['POST'])
def post():
    user = get_current_user()
    if not user:
        return redirect('/')

    text = request.form.get('text')
    image = request.files.get('image')

    image_filename = None
    if image and allowed_file(image.filename):
        image_filename = f"img_{datetime.now().strftime('%Y%m%d%H%M%S')}_{image.filename}"
        image.save(os.path.join(UPLOAD_FOLDER, image_filename))

    post_data = {
        "text": text,
        "image": image_filename,
        "user": user["name"],
        "user_photo": user["photo"],
        "date": datetime.now().strftime("%d/%m/%Y %H:%M")
    }

    posts = load_json(POSTS_FILE)
    posts.append(post_data)
    save_json(POSTS_FILE, posts)
    return redirect('/')

@app.route('/delete_post/<int:post_index>', methods=['POST'])
def delete_post(post_index):
    user = get_current_user()
    posts = load_json(POSTS_FILE)
    if 0 <= post_index < len(posts):
        if posts[post_index]["user"] == user["name"]:
            if posts[post_index].get("image"):
                img_path = os.path.join(UPLOAD_FOLDER, posts[post_index]["image"])
                if os.path.exists(img_path):
                    os.remove(img_path)
            posts.pop(post_index)
            save_json(POSTS_FILE, posts)
    return redirect('/')

# ------------------ Perfil ------------------

@app.route('/profile/<username>')
def profile(username):
    current_user = get_current_user()
    users = load_json(USERS_FILE)
    profile_user = next((u for u in users if u["name"] == username), None)

    if not profile_user:
        return "Usuário não encontrado", 404

    posts = load_json(POSTS_FILE)
    user_posts = [p for p in posts if p["user"] == username]

    return render_template('profile.html',
                           profile_user=profile_user,
                           posts=reversed(user_posts),
                           current_user=current_user)

@app.route('/edit_profile', methods=['POST'])
def edit_profile():
    user = get_current_user()
    if not user:
        return redirect('/')

    name = request.form.get('name')
    bio = request.form.get('bio')
    photo = request.files.get('photo')

    user['name'] = name
    user['bio'] = bio

    if photo and allowed_file(photo.filename):
        filename = f"user_{datetime.now().strftime('%Y%m%d%H%M%S')}_{photo.filename}"
        photo.save(os.path.join(UPLOAD_FOLDER, filename))
        user['photo'] = filename

    save_json(USERS_FILE, [user])
    return redirect(f"/profile/{name}")

# ------------------ Arquivos estáticos ------------------

@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(UPLOAD_FOLDER, filename)

@app.route('/<path:filename>')
def serve_file(filename):
    return send_from_directory('.', filename)

# ------------------ Rodar o servidor ------------------

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
