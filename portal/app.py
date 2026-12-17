"""Student application form and status page. Run with: flask --app portal.app run"""
import os
import secrets
from datetime import date

from dotenv import load_dotenv
from flask import Flask, redirect, render_template, session, url_for
from flask_wtf import FlaskForm
from wtforms import DateField, DecimalField, SelectField, StringField
from wtforms.validators import DataRequired, Email, InputRequired, Length, NumberRange, Optional, Regexp, ValidationError

from . import backends

load_dotenv()


def strip(value):
    return value.strip() if value else value


class ApplicationForm(FlaskForm):
    first_name = StringField("First name", [DataRequired(), Length(max=40)], filters=[strip], render_kw={"autocomplete": "given-name"})
    last_name = StringField("Last name", [DataRequired(), Length(max=80)], filters=[strip], render_kw={"autocomplete": "family-name"})
    email = StringField("Email", [DataRequired(), Email(), Length(max=80)], filters=[strip], render_kw={"type": "email", "autocomplete": "email"})
    phone = StringField("Phone (optional)", [Optional(), Regexp(r"^[\d\s()+.\-]{7,25}$", message="Use digits, spaces and + ( ) - . only.")],
                        filters=[strip], render_kw={"type": "tel", "autocomplete": "tel"})
    birth_date = DateField("Birth date", [InputRequired()], render_kw={"autocomplete": "bday"})
    program = SelectField("Program", choices=[("", "Choose a program")] + backends.PROGRAMS, validators=[DataRequired()])
    term = SelectField("Start term", choices=[("", "Choose a term")] + backends.TERMS, validators=[DataRequired()])
    gpa = DecimalField("GPA on a 4.0 scale (optional)", [Optional(), NumberRange(0, 4, "Enter a GPA between 0 and 4.")],
                       places=2, render_kw={"inputmode": "decimal"})

    def validate_birth_date(self, field):
        age = (date.today() - field.data).days / 365.25
        if not 14 <= age <= 100:
            raise ValidationError("Check the birth date. Applicants must be at least 14.")

    def payload(self):
        return {"firstName": self.first_name.data, "lastName": self.last_name.data, "email": self.email.data,
                "phone": self.phone.data or None, "birthDate": self.birth_date.data.isoformat(),
                "programCode": self.program.data, "termCode": self.term.data,
                "gpa": float(self.gpa.data) if self.gpa.data is not None else None}


class StatusForm(FlaskForm):
    reference = StringField("Reference number", [DataRequired()], filters=[strip], render_kw={"placeholder": "APP-000001"})
    email = StringField("Email", [DataRequired(), Email()], filters=[strip], render_kw={"type": "email", "autocomplete": "email"})


def create_app(backend=None, config=None):
    app = Flask(__name__)
    # Without a key in .env, sessions reset on every restart. Fine on your own machine.
    app.config.update(SECRET_KEY=os.getenv("PORTAL_SECRET_KEY") or secrets.token_hex(32), SESSION_COOKIE_SAMESITE="Lax")
    app.config.update(config or {})
    store = backend or backends.from_environment()

    @app.errorhandler(backends.BackendUnavailable)
    def unavailable(error):
        app.logger.error("Admissions system problem: %s", error)
        return render_template("message.html", title="We can't reach the admissions system",
                               text="Nothing was lost on your side. Please wait a few minutes, then check your status or try again."), 503

    @app.route("/", methods=["GET", "POST"])
    def apply():
        form = ApplicationForm()
        refused = None
        if form.validate_on_submit():
            try:
                session["result"] = store.submit(form.payload())
                return redirect(url_for("submitted"))
            except backends.ApplicationRefused as error:
                refused = str(error)
        return render_template("apply.html", form=form, refused=refused), 409 if refused else 200

    @app.get("/submitted")
    def submitted():
        result = session.get("result")
        return render_template("submitted.html", result=result) if result else redirect(url_for("apply"))

    @app.route("/status", methods=["GET", "POST"])
    def status():
        form = StatusForm()
        result, missing = None, False
        if form.validate_on_submit():
            result = store.status(form.reference.data, form.email.data)
            missing = result is None
        return render_template("status.html", form=form, result=result, missing=missing), 404 if missing else 200

    return app


app = create_app() if os.getenv("FLASK_RUN_FROM_CLI") else None
