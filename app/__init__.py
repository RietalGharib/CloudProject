"""BioLab Portal application factory."""
from flask import Flask, current_app, g, redirect, render_template, url_for

from app import auth, cli, config, db, health, security
from app.timeutil import lab_tz


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_mapping(test_config if test_config is not None else config.from_environment())

    db.init_app(app)
    security.init_app(app)
    health.init_app(app)
    cli.init_app(app)
    app.before_request(auth.load_current_user)

    from app.assistant import bp as assistant_bp
    from app.bookings.api import bp as bookings_api_bp
    from app.bookings.routes import bp as bookings_bp
    from app.sop_gate.routes import bp as sop_gate_bp
    from app.technician.routes import bp as technician_bp
    from app.sops.routes import bp as sops_bp

    for blueprint in (auth.bp, assistant_bp, bookings_bp, bookings_api_bp, sop_gate_bp, technician_bp, sops_bp):
        app.register_blueprint(blueprint)
    # Other bundles register their blueprints here, using the endpoint names
    # agreed in docs/integration/contracts.md (health, sops, equipment).

    _register_template_helpers(app)
    _register_error_pages(app)

    @app.get("/")
    def index():
        if g.user is None:
            return redirect(url_for("auth.login"))
        if g.user["role"] == "technician":
            return redirect(url_for("technician.schedule"))
        return redirect(url_for("bookings.new"))

    return app


def _register_template_helpers(app):
    def local(moment):
        return moment.astimezone(lab_tz())

    @app.template_filter("hm")
    def hm(moment):
        return f"{local(moment):%H:%M}"

    @app.template_filter("day_label")
    def day_label(value):
        day = local(value) if hasattr(value, "hour") else value
        return f"{day:%a} {day.day} {day:%b}"

    @app.template_filter("when")
    def when(moment):
        moment = local(moment)
        return f"{moment:%a} {moment.day} {moment:%b} {moment:%Y}, {moment:%H:%M}"

    def has_endpoint(name):
        return name in current_app.view_functions

    def sop_open_url(sop_version_id):
        # Bundle 3 (tasks 3.6/3.7) provides GET /sops/<id>/open -> presigned URL redirect.
        if has_endpoint("sops.open"):
            return url_for("sops.open", version_id=sop_version_id)
        return None

    app.jinja_env.globals.update(has_endpoint=has_endpoint, sop_open_url=sop_open_url)


def _register_error_pages(app):
    def render_error(error):
        return render_template("error.html", error=error), error.code

    for code in (400, 403, 404, 405, 413):
        app.register_error_handler(code, render_error)
