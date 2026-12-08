from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .models import Payment, Plan, Subscription


def plans(request):
    return render(request, "payments/plans.html", {"plans": Plan.objects.filter(is_active=True)})


@login_required
@require_POST
def checkout(request, slug):
    """Заглушка платёжного шлюза: в DEBUG подписка активируется сразу.

    В проде здесь создаётся платёж в ЮKassa/Stripe и редирект на их виджет,
    а активация происходит в webhook-обработчике.
    """
    plan = get_object_or_404(Plan, slug=slug, is_active=True)
    payment = Payment.objects.create(user=request.user, plan=plan, amount=plan.price)
    payment.status = Payment.Status.SUCCEEDED
    payment.save(update_fields=("status",))

    Subscription.objects.filter(user=request.user, is_active=True).update(is_active=False)
    Subscription.objects.create(user=request.user, plan=plan)

    return redirect("payments:success")


@login_required
def success(request):
    subscription = request.user.subscriptions.filter(is_active=True).first()
    return render(request, "payments/success.html", {"subscription": subscription})
