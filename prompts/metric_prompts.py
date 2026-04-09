MRR_PROMPT = """
MRR actual de Sosafe: ${mrr_total:,.0f} CLP
Usuarios activos: {active_users}
MRR por plataforma: iOS ${ios_mrr:,.0f} | Android ${android_mrr:,.0f}
MRR usuarios con cámara Sosafe: ${camera_mrr:,.0f} | Sin cámara: ${no_camera_mrr:,.0f}

Da el diagnóstico del MRR de Sosafe y los 2-3 accionables más importantes para hacerlo crecer este mes.
"""

CHURN_PROMPT = """
Churn rate global de Sosafe: {churn_pct:.1f}%
Total usuarios históricos: {total_users} | Activos hoy: {active_users} | Churneados: {churned_users}
Churn por plataforma: iOS {ios_churn:.1f}% | Android {android_churn:.1f}%
Churn usuarios con cámara: {camera_churn:.1f}% | Sin cámara: {no_camera_churn:.1f}%
Churn era pre-nov-2025: {pre_churn:.1f}% | post-nov-2025: {post_churn:.1f}%

Da el diagnóstico del churn de Sosafe y los 2-3 accionables más urgentes para reducirlo.
"""

CLTV_PROMPT = """
CLTV promedio Sosafe:
- Días activo promedio: {avg_days:.0f} días ({avg_months:.1f} meses)
- Valor en pesos: ${avg_pesos:,.0f} CLP
- CLTV usuarios con cámara: ${camera_pesos:,.0f} | Sin cámara: ${no_camera_pesos:,.0f}

Da el diagnóstico del CLTV y los accionables para aumentar el tiempo de vida del cliente.
"""

CAMERA_PROMPT = """
Impacto de cámara Sosafe Home en la retención:
- Usuarios CON cámara: {with_count} | Churn: {with_churn:.1f}% | Días promedio activo: {with_days:.0f}
- Usuarios SIN cámara: {without_count} | Churn: {without_churn:.1f}% | Días promedio activo: {without_days:.0f}

¿Qué dice este dato sobre la estrategia de cámaras de Sosafe? ¿Cómo usar esto para aumentar ventas y retención?
"""

PLATFORM_PROMPT = """
Comparación iOS vs Android en Sosafe:
- iOS: {ios_users} usuarios totales | MRR ${ios_mrr:,.0f} | Churn {ios_churn:.1f}% | CLTV ${ios_cltv:,.0f} | Días activo {ios_days:.0f}
- Android: {android_users} usuarios totales | MRR ${android_mrr:,.0f} | Churn {android_churn:.1f}% | CLTV ${android_cltv:,.0f} | Días activo {android_days:.0f}

¿Hay diferencias relevantes entre plataformas? ¿Qué accionables se desprenden para cada una?
"""

AUDIENCES_PROMPT = """
Audiencias churneadas de Sosafe disponibles para reactivar:
- 🔥 Paywall bloqueados (post-nov-2025, sin cámara, más calientes): {paywall_count} personas | MRR potencial ${paywall_mrr:,.0f}/mes
- 📷 Smartlab a migrar (cámara deprecated, ya son power users): {smartlab_count} personas | MRR potencial ${smartlab_mrr:,.0f}/mes
- 💀 Sin valor pre-2025 (nunca vivieron el producto bueno): {pre2025_count} personas | MRR potencial ${pre2025_mrr:,.0f}/mes
- ⭐ High value perdidos (Basic/Standard/Pro): {high_count} personas | MRR potencial ${high_mrr:,.0f}/mes
- 🎯 Activos en riesgo (sin cámara, menos de 60 días): {at_risk_count} personas

¿A cuál audiencia atacar primero? Dame el orden de prioridad con estrategia y mensaje específico para cada una.
"""
