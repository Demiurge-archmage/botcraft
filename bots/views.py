from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from payments.limits import can_create_bot, current_plan
from .forms import BlockForm, BotForm
from .models import Bot, BotBlock


def home(request):
    plans = []
    from payments.models import Plan

    plans = Plan.objects.all()
    return render(request, "bots/home.html", {"plans": plans})


@login_required
def dashboard(request):
    return render(request, "bots/dashboard.html", {"bots": request.user.bots.all()})


@login_required
def bot_create(request):
    allowed, plan = can_create_bot(request.user)
    if not allowed:
        messages.warning(
            request,
            f"Тариф «{plan.name}» позволяет создать не более "
            f"{plan.max_bots} ботов. Обновите тариф, чтобы продолжить.",
        )
        return redirect("payments:plans")
    if request.method == "POST":
        form = BotForm(request.POST)
        if form.is_valid():
            bot = form.save(commit=False)
            bot.owner = request.user
            bot.save()
            messages.success(request, "Бот создан. Добавьте первые блоки ответов.")
            return redirect("bots:bot_detail", pk=bot.pk)
    else:
        form = BotForm()
    return render(request, "bots/bot_form.html", {"form": form, "title": "Новый бот"})


@login_required
def bot_detail(request, pk):
    bot = get_object_or_404(Bot, pk=pk, owner=request.user)
    return render(
        request,
        "bots/bot_detail.html",
        {"bot": bot, "block_form": BlockForm()},
    )


@login_required
def bot_update(request, pk):
    bot = get_object_or_404(Bot, pk=pk, owner=request.user)
    if request.method == "POST":
        form = BotForm(request.POST, instance=bot)
        if form.is_valid():
            form.save()
            messages.success(request, "Настройки бота сохранены.")
            return redirect("bots:bot_detail", pk=bot.pk)
    else:
        form = BotForm(instance=bot)
    return render(
        request, "bots/bot_form.html", {"form": form, "title": f"Редактирование: {bot.name}"}
    )


@login_required
@require_POST
def bot_delete(request, pk):
    bot = get_object_or_404(Bot, pk=pk, owner=request.user)
    bot.delete()
    messages.success(request, f"Бот «{bot.name}» удалён.")
    return redirect("bots:dashboard")


@login_required
def block_add(request, pk):
    bot = get_object_or_404(Bot, pk=pk, owner=request.user)
    if request.method == "POST":
        plan = current_plan(request.user)
        if plan and plan.max_blocks and bot.blocks.count() >= plan.max_blocks:
            messages.warning(
                request,
                f"Тариф «{plan.name}» позволяет создать не более "
                f"{plan.max_blocks} блоков на бота. Обновите тариф, чтобы добавить больше.",
            )
            return redirect("payments:plans")
        form = BlockForm(request.POST)
        if form.is_valid():
            block = form.save(commit=False)
            block.bot = bot
            block.save()
            messages.success(request, f"Блок «{block.trigger}» добавлен.")
            return redirect("bots:bot_detail", pk=bot.pk)
    return redirect("bots:bot_detail", pk=bot.pk)


@login_required
@require_POST
def block_delete(request, pk):
    block = get_object_or_404(BotBlock, pk=pk, bot__owner=request.user)
    bot_pk = block.bot_id
    block.delete()
    messages.success(request, "Блок удалён.")
    return redirect("bots:bot_detail", pk=bot_pk)


@login_required
@require_POST
def bot_toggle(request, pk):
    """Переключает бота между «Активен» и «Остановлен»."""
    bot = get_object_or_404(Bot, pk=pk, owner=request.user)
    if bot.status == Bot.Status.ACTIVE:
        bot.status = Bot.Status.STOPPED
        messages.success(request, f"Бот «{bot.name}» остановлен.")
    else:
        bot.status = Bot.Status.ACTIVE
        messages.success(
            request,
            f"Бот «{bot.name}» активирован. Запустите рантайм: "
            "python manage.py run_bots",
        )
    bot.save(update_fields=("status", "updated_at"))
    return redirect("bots:bot_detail", pk=bot.pk)


@login_required
def bot_export(request, pk):
    """Выгружает конфигурацию бота в JSON."""
    bot = get_object_or_404(Bot, pk=pk, owner=request.user)
    data = {
        "name": bot.name,
        "welcome_text": bot.welcome_text,
        "blocks": [
            {
                "trigger": block.trigger,
                "trigger_type": block.trigger_type,
                "reply_text": block.reply_text,
                "order": block.order,
            }
            for block in bot.blocks.all()
        ],
    }
    response = JsonResponse(data, json_dumps_params={"ensure_ascii": False, "indent": 2})
    response["Content-Disposition"] = f'attachment; filename="bot-{bot.pk}.json"'
    return response
