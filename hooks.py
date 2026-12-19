def post_init_hook(env):
    """Charge le jeu de démonstration complet lorsque les données de démo sont activées."""
    module = env['ir.module.module'].search([('name', '=', 'sport_accreditation')], limit=1)
    if module.demo:
        from .demo.seed import seed_demo_data
        seed_demo_data(env)
