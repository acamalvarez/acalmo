import logging
from typing import Any

from django.conf import settings
from django.contrib import messages
from django.core.mail import EmailMessage
from django.http import HttpRequest, HttpResponse
from django.templatetags.static import static
from django.utils.decorators import method_decorator
from django.utils.translation import gettext_lazy as _
from django.views.generic.edit import FormView
from django_ratelimit.decorators import ratelimit

from .forms import ContactForm
from .models.project_models import Project
from .models.publication_models import Publication
from .models.qualification_models import Qualification
from .models.skill_models import Skill

logger = logging.getLogger(__name__)


def get_client_ip(request: HttpRequest) -> str:
    """Return the client IP address, preferring X-Forwarded-For behind Cloud Run."""
    x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
    if x_forwarded_for:
        return str(x_forwarded_for.split(",")[0].strip())
    return str(request.META.get("REMOTE_ADDR", ""))


def robots_txt(request: HttpRequest) -> HttpResponse:
    """Serve the repository robots.txt file as plain text."""
    content = (settings.BASE_DIR / "robots.txt").read_text(encoding="utf-8")
    return HttpResponse(content, content_type="text/plain")


class HomeView(FormView):
    template_name = "portfolio/index.html"
    form_class = ContactForm
    success_url = "/"

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)
        context["projects"] = Project.objects.filter(featured=True, active=True)
        context["publications"] = Publication.objects.filter(featured=True)
        context["skills"] = Skill.objects.prefetch_related("subskill_set").all()
        context["educations"] = Qualification.objects.filter(qualification_type=Qualification.EDUCATION)
        context["works"] = Qualification.objects.filter(qualification_type=Qualification.WORK)
        context["chatbot_api_url"] = settings.CHATBOT_API_URL
        context["og_image_url"] = self.request.build_absolute_uri(static("img/perfil.png"))
        return context

    @method_decorator(ratelimit(key="ip", rate="5/m", method="POST", block=True))
    def post(self, request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponse:
        return super().post(request, *args, **kwargs)

    def form_valid(self, form: Any) -> HttpResponse:
        email = form.cleaned_data["email"]
        message = form.cleaned_data["message"]
        name = form.cleaned_data["name"]
        subject = form.cleaned_data["subject"]

        form.save()

        email_body = f"From: {email}\n{name}\n{message}"
        email_message = EmailMessage(
            subject=subject,
            body=email_body,
            from_email=settings.EMAIL_HOST_USER,
            to=[settings.EMAIL_HOST_USER],
            reply_to=[email],
        )

        try:
            email_message.send(fail_silently=False)
        except Exception:
            logger.exception("Failed to send contact notification email for submission from %s", email)

        messages.add_message(self.request, messages.SUCCESS, _("Message sent successfully!"))

        return super().form_valid(form)
