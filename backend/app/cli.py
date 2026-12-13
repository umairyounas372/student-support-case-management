"""Trusted local operator commands. Passwords are prompted, never command arguments."""

import click
from sqlalchemy.exc import IntegrityError

from .extensions import db
from .models import User
from .modules.auth.services import audit
from .modules.auth.validation import normalise_login, password_policy


def register_commands(app):
    @app.cli.command("init-db")
    def init_db():
        """Create registered tables; never erase existing data."""
        db.create_all()
        click.echo("Identity and case schemas initialised; existing records preserved.")

    @app.cli.command("create-user")
    @click.option("--login", prompt=True)
    @click.option("--name", prompt=True)
    @click.option(
        "--role", type=click.Choice(["student", "staff", "admin"]), prompt=True
    )
    @click.option("--student-number", default=None)
    @click.option("--course", default=None)
    @click.option(
        "--temporary", is_flag=True, help="Require a password change on first sign-in."
    )
    @click.password_option()
    def create_user(login, name, role, student_number, course, temporary, password):
        """Provision an account with trusted host access; not a public registration route."""
        try:
            login = normalise_login(login)
            password_policy(password)
            if not 1 <= len(name.strip()) <= 120:
                raise ValueError("Name must contain 1-120 characters.")
            if role == "student":
                if not student_number or not course:
                    raise ValueError("Students require --student-number and --course.")
                if (
                    not 1 <= len(student_number.strip()) <= 40
                    or not 1 <= len(course.strip()) <= 120
                ):
                    raise ValueError("Invalid student number or course length.")
            user = User(
                login=login,
                full_name=name.strip(),
                role=role,
                student_number=student_number.strip() if role == "student" else None,
                course=course.strip() if role == "student" else None,
                must_change_password=temporary,
            )
            user.set_password(password)
            db.session.add(user)
            db.session.flush()
            audit("operator_account_created", target_id=user.id)
            db.session.commit()
        except ValueError as error:
            raise click.ClickException(str(error)) from error
        except IntegrityError as error:
            db.session.rollback()
            raise click.ClickException(
                "Username or student number already exists."
            ) from error
        click.echo(f"Created {role} account: {login}")
