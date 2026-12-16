"""Pure policy primitive; callers must supply server-verified identity and permissions."""
ALLOWED = frozenset({'contacts.read', 'contacts.create', 'contacts.update'})

def authorize(actor_tenant, target_tenant, permissions, action):
    return bool(actor_tenant and actor_tenant == target_tenant and action in ALLOWED and action in permissions)
