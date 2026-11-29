from flask import g, request

from app.modules.users.schemas import (
    ban_schema,
    set_roles_schema,
    update_profile_schema,
    user_schema,
    users_schema,
)
from app.modules.users.service import user_service
from app.shared.pagination import page_meta, parse_list_args
from app.shared.response import api_response
from app.shared.validation import load


class UserController:
    def __init__(self, service=user_service):
        self.service = service

    # --- the logged-in user ---

    def me(self):
        user = self.service.get_user(g.user_id)
        return api_response("success", "Profile fetched", user_schema.dump(user))

    def update_me(self):
        data = load(update_profile_schema, request.get_json(silent=True))
        user = self.service.update_profile(g.user_id, data)
        return api_response("success", "Profile updated", user_schema.dump(user))

    # --- admin ---

    def list_users(self):
        params = parse_list_args(request.args)
        banned = request.args.get("banned")
        page = self.service.list_users(
            search=params["search"],
            banned={"true": True, "false": False}.get(banned),
            sort=params["sort"],
            order=params["order"],
            page=params["page"],
            per_page=params["per_page"],
        )
        return api_response("success", "Users fetched", {
            "users": users_schema.dump(page.items),
            "pagination": page_meta(page),
        })

    def get_user(self, user_id):
        user = self.service.get_user(user_id)
        return api_response("success", "User fetched", user_schema.dump(user))

    def set_roles(self, user_id):
        data = load(set_roles_schema, request.get_json(silent=True))
        user = self.service.set_roles(user_id, data["roles"], acting_user_id=g.user_id)
        return api_response("success", "Roles updated", user_schema.dump(user))

    def ban(self, user_id):
        data = load(ban_schema, request.get_json(silent=True))
        user = self.service.ban(user_id, data["reason"], acting_user_id=g.user_id)
        return api_response("success", "User banned", user_schema.dump(user))

    def unban(self, user_id):
        user = self.service.unban(user_id)
        return api_response("success", "User unbanned", user_schema.dump(user))


user_controller = UserController()
