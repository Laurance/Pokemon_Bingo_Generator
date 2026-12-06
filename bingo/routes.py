"""Home page, per-mode game pages and JSON API, card PDFs, and image serving."""

from io import BytesIO
from urllib.parse import urlsplit

from flask import (
    Blueprint,
    abort,
    current_app,
    jsonify,
    redirect,
    render_template,
    request,
    send_file,
    send_from_directory,
    url_for,
)

from .card_pdf import render_pdf
from .cards import MAX_CARDS, CardRequestError, generate_cards, validate_count
from .game import GameCompleteError
from .modes import MODE_ALIASES, resolve_mode_id

bp = Blueprint("bingo", __name__)


@bp.before_request
def reject_cross_site_posts():
    # Another website open in the same browser could otherwise draw or reset the game.
    origin = request.headers.get("Origin")
    if request.method == "POST" and origin and urlsplit(origin).netloc != request.host:
        abort(403)


def _modes():
    return current_app.extensions["bingo.modes"]


def _game(mode_id):
    """The game store of a mode that can be played, or 404 (only playable modes have one)."""
    game = current_app.extensions["bingo.games"].get(resolve_mode_id(mode_id))
    if game is None:
        abort(404)
    return game


def _item_json(item):
    image = None
    if item.image is not None:
        filename = item.image.relative_to(current_app.config["IMAGES_DIR"]).as_posix()
        image = url_for("bingo.image", filename=filename)
    return {"name": item.name, "image": image}


def _draw_json(draw):
    return {"number": draw.number, "drawn_at": draw.drawn_at, **_item_json(draw.item)}


def _state_json(state):
    return {
        "run": state.run_number,
        "run_file": state.run_file,
        "draws": [_draw_json(d) for d in state.draws],
        "remaining": state.remaining,
        "total": state.total,
        "complete": state.complete,
    }


def _families():
    """Home page tiles: one per family (Bible's languages share a tile), in registry order."""
    families = {}
    for status in _modes().values():
        families.setdefault(status.mode.family, []).append(status)
    return [
        {
            "id": family,
            "title": statuses[0].mode.title,
            "modes": statuses,
            "languages": statuses[0].mode.language is not None,
            "playable": [s for s in statuses if s.available],
        }
        for family, statuses in families.items()
    ]


@bp.get("/")
def index():
    return render_template(
        "home.html", families=_families(), modes=list(_modes().values()), max_cards=MAX_CARDS
    )


@bp.get("/play/<mode_id>")
def play(mode_id):
    if mode_id in MODE_ALIASES:
        return redirect(url_for("bingo.play", mode_id=MODE_ALIASES[mode_id]), code=308)
    game = _game(mode_id)
    status = _modes()[mode_id]
    return render_template(
        "game.html",
        mode="server",
        game=status.mode,
        catalogue=[_item_json(item) for item in status.catalogue],
        state=_state_json(game.state()),
        api={
            "draw": url_for("bingo.draw", mode_id=mode_id),
            "reset": url_for("bingo.reset", mode_id=mode_id),
        },
    )


@bp.get("/api/<mode_id>/state")
def state(mode_id):
    return jsonify(_state_json(_game(mode_id).state()))


@bp.post("/api/<mode_id>/draw")
def draw(mode_id):
    game = _game(mode_id)
    try:
        drawn, new_state = game.draw()
    except GameCompleteError as exc:
        return jsonify(error=str(exc), state=_state_json(game.state())), 409
    return jsonify(draw=_draw_json(drawn), state=_state_json(new_state))


@bp.post("/api/<mode_id>/reset")
def reset(mode_id):
    return jsonify(_state_json(_game(mode_id).reset()))


@bp.get("/cards.pdf")
def cards_pdf():
    """Download `count` random cards for `mode` as one PDF. Every bad request is a 400 + message."""
    status = _modes().get(resolve_mode_id(request.args.get("mode", "")))
    if status is None:
        return jsonify(error="Choose which game the cards are for."), 400
    if not status.available:
        return jsonify(error=f"{status.mode.game_title} isn't available yet."), 400
    try:
        count = validate_count(request.args.get("count"))
        cards = generate_cards(status.mode, status.catalogue, count)
    except CardRequestError as exc:
        return jsonify(error=str(exc)), 400
    return send_file(
        BytesIO(render_pdf(status.mode, cards)),
        mimetype="application/pdf",
        as_attachment=True,
        download_name=f"{status.mode.id}-bingo-cards-{count}.pdf",
    )


SERVED_IMAGE_TYPES = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg")


@bp.get("/images/<path:filename>")
def image(filename):
    """Game pictures only: not the catalogue CSVs."""
    if not filename.lower().endswith(SERVED_IMAGE_TYPES):
        abort(404)
    return send_from_directory(current_app.config["IMAGES_DIR"], filename)
