"""The permission knowledge.search needs (plan Task K.8). The identity layer's role table (identity/grants.py) and
Cedar policies (config/cedar/agents.cedar) have no role for it yet, and both are that layer's files, so the role is
written here for it to add: the same entry in ROLE_PERMISSIONS, and these two Cedar permits. Until then no grant can
carry it, so knowledge.search is refused for every agent, which matches "none does by default"."""
ROLE = "role:knowledge_reader"
ROLE_PERMISSIONS = [
    ("read", "knowledge_index", ("keyword_search", "vector_search")),
    ("call", "capability:knowledge.search", ("step_runner",)),
]
CEDAR = """
// role:knowledge_reader (plan Task K.8): search knowledge collections. The collection's `readers` must also list the agent.
permit (principal in Role::"role:knowledge_reader", action == Action::"read", resource == Resource::"knowledge_index")
when { !context.check_component || ["keyword_search", "vector_search"].contains(context.component) };
permit (principal in Role::"role:knowledge_reader", action == Action::"call", resource == Resource::"capability:knowledge.search")
when { !context.check_component || ["step_runner"].contains(context.component) };
"""
