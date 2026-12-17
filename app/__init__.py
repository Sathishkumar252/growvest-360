from datetime import timedelta
from flask import Flask
from config import Config
from .extensions import db, migrate, login_manager, csrf
from .hardening import init_security
from .services.deploy import reset_available
from .services.formatting import indian


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    secret = app.config.get('SECRET_KEY')
    if not secret:
        raise RuntimeError('SECRET_KEY missing. Add it to your .env file.')
    if len(secret) < 32:
        raise RuntimeError('SECRET_KEY is too short. Use at least 32 random characters.')

    db.init_app(app)
    migrate.init_app(app, db)
    csrf.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message_category = 'warning'
    init_security(app)

    app.add_template_filter(indian, 'indian')   # ₹4,20,000.00 style

    @app.context_processor
    def deployment_flags():
        """Templates-ku: reset email velai seiyum-aa, demo banner kaattanuma."""
        return {
            'reset_available': reset_available(app),
            'demo_notice': bool(app.config.get('DEMO_NOTICE')),
        }

    @app.template_filter('ist')
    def ist(value, fmt='%d %b %Y, %I:%M %p'):
        """UTC time-ah Indian time-ku (IST) maathi kaattum."""
        if value is None:
            return ''
        return (value + timedelta(hours=5, minutes=30)).strftime(fmt)

    from . import models  # noqa: F401

    from .main.routes import main_bp
    from .auth.routes import auth_bp
    from .recovery.routes import recovery_bp
    from .account.routes import account_bp
    from .dashboard.routes import dashboard_bp
    from .profile.routes import profile_bp
    from .salary.routes import salary_bp
    from .calculators.routes import calc_bp
    from .calculators.advanced import advanced_bp
    from .hub.routes import hub_bp
    from .plan.routes import plan_bp
    from .goals.routes import goals_bp
    from .history.routes import history_bp
    from .reports.routes import reports_bp
    from .assistant.routes import assistant_bp
    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(recovery_bp)
    app.register_blueprint(account_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(profile_bp)
    app.register_blueprint(salary_bp)
    app.register_blueprint(calc_bp)
    app.register_blueprint(advanced_bp)
    app.register_blueprint(hub_bp)
    app.register_blueprint(plan_bp)
    app.register_blueprint(goals_bp)
    app.register_blueprint(history_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(assistant_bp)

    return app