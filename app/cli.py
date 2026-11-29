from pathlib import Path

import click
from flask import current_app
from flask.cli import with_appcontext

from app.extensions import db
from app.modules.auth.tokens import generate_private_key_pem
from app.modules.users.repository import user_repository
from app.shared.security import hash_password


@click.command("generate-keys")
@click.option("--path", default=None, help="Where to write the private key (PEM).")
@click.option("--if-missing", is_flag=True, help="Do nothing if the key already exists.")
def generate_keys(path, if_missing):
    """Create an RSA private key for signing JWTs (local dev)."""
    target = Path(path or "keys/private.pem")
    if target.exists():
        if if_missing:
            return
        raise click.ClickException(f"{target} already exists")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(generate_private_key_pem())
    target.chmod(0o600)
    click.echo(f"wrote {target}")


@click.command("create-admin")
@click.option("--email", prompt=True)
@click.option("--name", prompt="Full name")
@click.password_option()
@with_appcontext
def create_admin(email, name, password):
    """Create an admin user, or give an existing user the admin role."""
    admin_role = current_app.config["ADMIN_ROLE"]
    user = user_repository.get_by_email(email)
    if user:
        user.roles = sorted(set(user.roles or []) | {admin_role})
        click.echo(f"{email} already existed, admin role added")
    else:
        user_repository.create(email=email.strip().lower(), full_name=name,
                               password_hash=hash_password(password), roles=[admin_role])
        click.echo(f"created admin {email}")
    db.session.commit()
