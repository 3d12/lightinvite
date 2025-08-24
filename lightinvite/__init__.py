import os
import datetime
from flask import Flask
from werkzeug.middleware.proxy_fix import ProxyFix

__version__ = "1.0.0"


def create_app(test_config=None):
    """Create and configure the app."""
    # Create and configure the app
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        SECRET_KEY='dev',
        DATABASE=os.path.join(app.instance_path, 'lightinvite.sqlite'),
        ADMIN_KEY='admin_secret_key_123',  # Change this in production
        VERSION=__version__,
        # Event config, change this in the config file
        # These values can contain HTML, which will be rendered into the template
        EVENT_NAME="Example's Surprise Event",
        EVENT_DESCRIPTION="Please let us know if you will be attending the event.",
        EVENT_WHEN="Saturday, August 23rd, 2025 -- 1pm-3pm",
        EVENT_WHERE='<a href="https://maps.app.goo.gl/eYuX5pfnEsQRV2U87" target="_blank">1600 Amphitheatre Pkwy, Mountain View, CA 94043</a>'
    )

    if test_config is None:
        # Load the instance config, if it exists, when not testing
        app.config.from_pyfile('config.py', silent=True)
    else:
        # Load the test config if passed in
        app.config.from_mapping(test_config)

    # inject the config into the app context for access via jinja templates
    @app.context_processor
    def inject_config():
        return dict(app_config=app.config)

    # Ensure the instance folder exists
    try:
        os.makedirs(app.instance_path)
    except OSError:
        pass

    # Initialize database
    from . import db
    db.init_app(app)

    # Register blueprints
    from . import auth, main, admin
    app.register_blueprint(auth.bp)
    app.register_blueprint(main.bp)
    app.register_blueprint(admin.bp)
    app.add_url_rule('/', endpoint='index')

    @app.template_filter('localtime')
    def localtime_filter(dt):
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=datetime.timezone.utc)
        local_tz = datetime.datetime.now().astimezone().tzinfo
        local_dt = dt.astimezone(local_tz)
        return local_dt.strftime("%B %d, %Y at %I:%M %p %Z")

    # Uncomment this to apply ProxyFix for nginx reverse proxy
    #app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)

    return app
