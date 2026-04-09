"""
Módulos de IA para audiencias: Q&A, creación de email y push notification.
"""
import os
import pandas as pd


def _has_key() -> bool:
    return bool(os.environ.get('ANTHROPIC_API_KEY'))


def _client():
    import httpx
    from anthropic import Anthropic
    http = httpx.Client(trust_env=False)
    return Anthropic(api_key=os.environ['ANTHROPIC_API_KEY'], http_client=http)


def _segment_summary(label: str, seg: pd.DataFrame) -> str:
    """Construye un resumen de texto del segmento para darle contexto a Claude."""
    n = len(seg)
    if n == 0:
        return f"Segmento '{label}': 0 usuarios."

    lines = [f"Segmento: {label}", f"Total usuarios: {n}"]

    if 'mrr_contribution' in seg.columns:
        total_mrr = int(seg['mrr_contribution'].sum())
        avg_mrr = int(seg['mrr_contribution'].mean()) if n > 0 else 0
        lines.append(f"MRR potencial total: ${total_mrr:,} CLP/mes")
        lines.append(f"MRR promedio por usuario: ${avg_mrr:,} CLP/mes")

    if 'has_sosafe_camera' in seg.columns:
        cam_pct = round(seg['has_sosafe_camera'].mean() * 100, 1)
        lines.append(f"Con camara Sosafe Home: {cam_pct}%")

    if 'has_tuya_camera' in seg.columns:
        tuya_pct = round(seg['has_tuya_camera'].mean() * 100, 1)
        lines.append(f"Con camara Tuya: {tuya_pct}%")

    if 'platform' in seg.columns:
        plat = seg['platform'].value_counts().to_dict()
        lines.append(f"Plataforma: {plat}")

    if 'Description' in seg.columns:
        top_plans = seg['Description'].value_counts().head(3).to_dict()
        lines.append(f"Planes mas comunes: {top_plans}")

    if 'days_active' in seg.columns:
        avg_days = round(seg['days_active'].mean(), 0)
        lines.append(f"Dias activo promedio: {int(avg_days)} dias")

    if 'days_until_expiry' in seg.columns:
        avg_exp = round(seg['days_until_expiry'].mean(), 0)
        lines.append(f"Dias hasta expiracion promedio: {int(avg_exp)} dias")

    return "\n".join(lines)


def ask_audience(label: str, seg: pd.DataFrame, question: str) -> str:
    """Responde una pregunta libre sobre la audiencia usando los datos reales del segmento."""
    if not _has_key():
        return "Configura tu ANTHROPIC_API_KEY en el archivo .env para usar esta funcion."
    if not question.strip():
        return "Escribe una pregunta para continuar."

    summary = _segment_summary(label, seg)
    prompt = f"""Eres un experto en marketing y retencion para Sosafe, una app de seguridad comunitaria en Chile.

Datos reales de la audiencia:
{summary}

Pregunta del equipo:
{question}

Responde en espanol, de forma directa y accionable. Maximo 300 palabras."""

    try:
        resp = _client().messages.create(
            model='claude-sonnet-4-6',
            max_tokens=600,
            messages=[{'role': 'user', 'content': prompt}]
        )
        return resp.content[0].text
    except Exception as e:
        return f"Error al consultar la IA: {e}"


def create_email(label: str, seg: pd.DataFrame, offer: str) -> str:
    """Genera el copy completo de un email para la audiencia con la oferta indicada."""
    if not _has_key():
        return "Configura tu ANTHROPIC_API_KEY en el archivo .env para usar esta funcion."
    if not offer.strip():
        return "Describe tu oferta primero."

    summary = _segment_summary(label, seg)
    prompt = f"""Eres copywriter experto en email marketing para Sosafe, una app de seguridad comunitaria en Chile. \
El tono de Sosafe es cercano, confiable y orientado a la seguridad del hogar y la comunidad.

Audiencia objetivo:
{summary}

Oferta a comunicar: {offer}

Crea un email completo en espanol con el siguiente formato exacto:

ASUNTO: [subject line que genere apertura, maximo 60 caracteres]
PREHEADER: [texto de preview, maximo 90 caracteres]

---

[Cuerpo del email: saludo personalizado al contexto de la audiencia, desarrollo del mensaje \
conectando la oferta con el motivo especifico por el que esta audiencia importa, CTA claro. \
Tono directo y humano. 150-250 palabras.]

CTA: [texto del boton de accion]

Saludos,
El equipo Sosafe"""

    try:
        resp = _client().messages.create(
            model='claude-sonnet-4-6',
            max_tokens=900,
            messages=[{'role': 'user', 'content': prompt}]
        )
        return resp.content[0].text
    except Exception as e:
        return f"Error al generar el email: {e}"


def create_push(label: str, seg: pd.DataFrame, offer: str) -> str:
    """Genera 3 opciones de push notification para la audiencia con la oferta indicada."""
    if not _has_key():
        return "Configura tu ANTHROPIC_API_KEY en el archivo .env para usar esta funcion."
    if not offer.strip():
        return "Describe tu oferta primero."

    summary = _segment_summary(label, seg)
    prompt = f"""Eres copywriter experto en push notifications para Sosafe, una app de seguridad \
comunitaria en Chile. Las notificaciones deben sentirse personales, urgentes y relevantes.

Audiencia objetivo:
{summary}

Oferta a comunicar: {offer}

Crea 3 opciones de push notification en espanol. Formato exacto para cada una:

OPCION 1 — [por que recomendada]
Titulo: [maximo 50 caracteres]
Mensaje: [maximo 100 caracteres]

OPCION 2 — [enfoque alternativo]
Titulo: [maximo 50 caracteres]
Mensaje: [maximo 100 caracteres]

OPCION 3 — [variante urgencia/escasez]
Titulo: [maximo 50 caracteres]
Mensaje: [maximo 100 caracteres]

Ordenalas de mas a menos recomendada."""

    try:
        resp = _client().messages.create(
            model='claude-sonnet-4-6',
            max_tokens=500,
            messages=[{'role': 'user', 'content': prompt}]
        )
        return resp.content[0].text
    except Exception as e:
        return f"Error al generar el push: {e}"
