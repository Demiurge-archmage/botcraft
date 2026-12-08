from .models import Plan, Subscription


def current_subscription(user):
    if not user.is_authenticated:
        return None
    return (
        Subscription.objects.filter(user=user, is_active=True)
        .select_related("plan")
        .first()
    )


def current_plan(user) -> Plan:
    """Тариф пользователя: платный, если есть, иначе бесплатный."""
    sub = current_subscription(user)
    if sub:
        return sub.plan
    return Plan.objects.filter(slug="free").first()


def can_create_bot(user):
    """(можно ли создать, тариф). Без тарифа — запрет."""
    plan = current_plan(user)
    if plan is None:
        return False, None
    return user.bots.count() < plan.max_bots, plan


def can_broadcast(user):
    """(доступны ли рассылки, тариф). Рассылки — платная функция."""
    plan = current_plan(user)
    if plan is None:
        return False, None
    return plan.allows_broadcasts, plan
