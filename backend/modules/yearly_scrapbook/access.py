"""年度手账模块访问控制配置。"""

DEFAULT_MODULES = ("legal-assistant", "vocal-coach")
YEARLY_SCRAPBOOK_MODULE_ID = "yearly-scrapbook"
SCRAPBOOK_PATH = "/yearly-scrapbook"
SCRAPBOOK_ALLOWED_USERNAME = "bethany_wang"


def is_scrapbook_username(username: str) -> bool:
    return username == SCRAPBOOK_ALLOWED_USERNAME


def allowed_modules_for_username(username: str) -> list[str]:
    modules = list(DEFAULT_MODULES)
    if is_scrapbook_username(username):
        modules.append(YEARLY_SCRAPBOOK_MODULE_ID)
    return modules
