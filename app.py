from flask import Flask, render_template, redirect, request, session
import json
import random
import time
import datetime

app = Flask(__name__)
app.secret_key = "secret123"


DATA_FILE = "words.json"
STATS_FILE = "stats.json"


# -------------------
# WORD STORAGE
# -------------------

def load_words():

    with open(DATA_FILE) as f:
        words = json.load(f)

    for w in words:

        if "interval" not in w:
            w["interval"] = 1

        if "next_review" not in w:
            w["next_review"] = 0

    return words


def save_words(words):

    with open(DATA_FILE, "w") as f:
        json.dump(words, f, indent=2)


words = load_words()
words = sorted(words, key=lambda x: x["word"].lower())


# -------------------
# FILTER
# -------------------

def get_selected_words():

    letter = session.get("letter")

    if not letter:
        return words

    if letter == "random":
        temp = words[:]
        random.shuffle(temp)
        return temp

    return [
        w for w in words
        if w["word"].startswith(letter.lower())
    ]


# -------------------
# STATS
# -------------------

def log_attempt(result):

    try:
        with open(STATS_FILE) as f:
            stats = json.load(f)
    except:
        stats = []

    stats.append({
        "time": datetime.datetime.now().isoformat(),
        "result": result
    })

    with open(STATS_FILE, "w") as f:
        json.dump(stats, f, indent=2)


# -------------------
# CARD SELECTION
# -------------------

def get_due_words():

    selected = get_selected_words()

    now = time.time()

    return [
        w for w in selected
        if w["next_review"] <= now
    ]


current_word = None


# -------------------
# LETTER PAGE
# -------------------

@app.route("/")
def choose():

    letters = sorted(
        set(w["word"][0].upper() for w in words)
    )

    return render_template(
        "choose.html",
        letters=letters
    )


@app.route("/set/<letter>")
def set_letter(letter):

    session["letter"] = letter

    return redirect("/card")


# -------------------
# CARD
# -------------------

@app.route("/card")
def home():

    global current_word

    due = get_due_words()

    if not due:
        due = get_selected_words()

    current_word = random.choice(due)

    return render_template(
        "index.html",
        word=current_word
    )


@app.route("/known")
def known():

    global current_word

    for w in words:

        if w["word"] == current_word["word"]:

            w["interval"] *= 2

            w["next_review"] = (
                time.time()
                + w["interval"] * 86400
            )

    save_words(words)

    log_attempt("known")

    return redirect("/card")


@app.route("/again")
def again():

    global current_word

    for w in words:

        if w["word"] == current_word["word"]:

            w["interval"] = 1

            w["next_review"] = time.time() + 600

    save_words(words)

    log_attempt("again")

    return redirect("/card")


# -------------------
# ADD
# -------------------

@app.route("/add", methods=["GET", "POST"])
def add_word():

    if request.method == "POST":

        new_word = {

            "word": request.form["word"],
            "meaning": request.form["meaning"],
            "synonym": request.form["synonym"],
            "synonym_note": request.form["synonym_note"],
            "memory_tip": request.form["memory_tip"],
            "example": request.form["example"],
            "interval": 1,
            "next_review": 0
        }

        words.append(new_word)

        save_words(words)

        return redirect("/card")

    return render_template("add.html")


# -------------------
# STATS
# -------------------

@app.route("/stats")
def stats():

    with open(STATS_FILE) as f:
        stats = json.load(f)

    known = sum(
        1 for s in stats
        if s["result"] == "known"
    )

    again = sum(
        1 for s in stats
        if s["result"] == "again"
    )

    return render_template(
        "stats.html",
        known=known,
        again=again
    )


@app.route("/words")
def word_list():

    return render_template(
        "words.html",
        words=words
    )


app.run(debug=True)