"""Génération des exports CSV anonymisés et du rapport analytique PDF complet en français."""

from __future__ import annotations

import io
from datetime import datetime, timezone
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    Image,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


class ReportGenerator:
    """Exporte les données filtrées en CSV et génère un rapport PDF structuré."""

    def generate_csv_bytes(self, df: pd.DataFrame) -> bytes:
        """Génère un export CSV UTF-8 BOM des enregistrements anonymisés."""
        export_cols = [
            "line_number",
            "timestamp",
            "client_id",
            "method",
            "url",
            "protocol",
            "status",
            "status_class",
            "size",
            "referrer",
            "user_agent",
        ]
        available_cols = [c for c in export_cols if c in df.columns]
        out_df = df[available_cols].copy()
        rename_fr = {
            "line_number": "numero_ligne",
            "timestamp": "horodatage_utc",
            "client_id": "identifiant_client_anonymise",
            "method": "methode_http",
            "url": "ressource_url",
            "protocol": "protocole",
            "status": "code_statut",
            "status_class": "classe_statut",
            "size": "taille_octets",
            "referrer": "referer",
            "user_agent": "user_agent",
        }
        out_df = out_df.rename(columns=rename_fr)
        csv_text = out_df.to_csv(index=False, encoding="utf-8-sig")
        return csv_text.encode("utf-8-sig")

    def generate_pdf_bytes(self, analysis_payload: dict[str, Any]) -> bytes:
        """Construit un rapport analytique complet au format PDF avec graphiques intégrés."""
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            leftMargin=1.8 * cm,
            rightMargin=1.8 * cm,
            topMargin=1.8 * cm,
            bottomMargin=1.8 * cm,
            title="Log Analyzer — Rapport d'analyse des journaux HTTP",
        )

        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            "SillageTitle",
            parent=styles["Title"],
            fontSize=20,
            textColor=colors.HexColor("#18181b"),
            spaceAfter=10,
        )
        h1_style = ParagraphStyle(
            "SillageH1",
            parent=styles["Heading1"],
            fontSize=13,
            textColor=colors.HexColor("#065f46"),
            spaceBefore=14,
            spaceAfter=6,
        )
        h2_style = ParagraphStyle(
            "SillageH2",
            parent=styles["Heading2"],
            fontSize=11,
            textColor=colors.HexColor("#27272a"),
            spaceBefore=8,
            spaceAfter=4,
        )
        body_style = ParagraphStyle(
            "SillageBody",
            parent=styles["BodyText"],
            fontSize=9.5,
            leading=13.5,
            textColor=colors.HexColor("#27272a"),
            spaceAfter=5,
        )
        small_style = ParagraphStyle(
            "SillageSmall",
            parent=styles["BodyText"],
            fontSize=8.5,
            leading=11.5,
            textColor=colors.HexColor("#52525b"),
        )

        meta = analysis_payload["metadata"]
        fmt = analysis_payload["format_detection"]
        quality = analysis_payload["data_quality"]
        stats = analysis_payload["general_stats"]
        status_data = analysis_payload["status_analysis"]
        traffic_data = analysis_payload["traffic_analysis"]
        resource_data = analysis_payload["resource_analysis"]
        interp = analysis_payload["interpretations"]

        story: list[Any] = []

        # En-tête
        story.append(Paragraph("Log Analyzer — Rapport d'analyse des journaux HTTP", title_style))
        story.append(
            Paragraph(
                f"Document généré le {datetime.now(timezone.utc).strftime('%d/%m/%Y à %H:%M UTC')}. "
                "Les adresses IP clientes ont été pseudonymisées avant inclusion dans ce rapport.",
                small_style,
            )
        )
        story.append(Spacer(1, 10))

        # 1. Description du jeu de données
        story.append(Paragraph("1. Jeu de données et format identifié", h1_style))
        period_str = (
            f"Du {stats['time_range']['start']} au {stats['time_range']['end']} ({stats['time_range']['duration_human']})"
            if stats.get("time_range")
            else "Non disponible"
        )
        info_rows = [
            ["Fichier analysé", meta.get("original_filename", "N/A")],
            ["Provenance", meta.get("source_origin", "Serveur HTTP / Mini-site Web")],
            ["Taille du fichier", meta.get("size_human", "N/A")],
            ["Format retenu", f"{fmt.get('format_label', '')} (confiance : {fmt.get('confidence', 0)} %)"],
            ["Période couverte", period_str],
            ["Champs extraits", ", ".join(analysis_payload.get("extracted_fields", [])) or "Aucun"],
        ]
        story.append(self._styled_table(info_rows, col_widths=[4.8 * cm, 12.6 * cm]))
        story.append(Spacer(1, 8))

        # 2. Résumé du nettoyage et qualité
        story.append(Paragraph("2. Qualité des données et nettoyage", h1_style))
        q_rows = [
            ["Indicateur de qualité", "Valeur"],
            ["Lignes originales lues", str(quality["total_original_lines"])],
            ["Enregistrements valides conservés", str(quality["valid_records"])],
            ["Lignes invalides ou malformées", str(quality["invalid_records"])],
            ["Total des lignes écartées", str(quality["discarded_records"])],
            ["Doublons exacts détectés", str(quality["duplicates_detected"])],
            ["Enregistrements valides avec champs optionnels manquants", str(quality["records_with_missing_fields"])],
            ["Taux de conservation", f"{quality['cleaning_success_rate']} %"],
        ]
        story.append(self._styled_table(q_rows, col_widths=[11.4 * cm, 6.0 * cm], has_header=True))
        story.append(Spacer(1, 8))

        # 3. Indicateurs statistiques généraux
        story.append(Paragraph("3. Indicateurs statistiques généraux", h1_style))
        if not stats.get("empty"):
            s_rows = [
                ["Indicateur", "Valeur mesurée"],
                ["Nombre total de requêtes HTTP", str(stats["total_requests"])],
                ["Requêtes réussies (2xx)", f"{stats['successful_requests']} ({stats['success_rate']} %)"],
                ["Redirections (3xx)", f"{stats['redirect_requests']} ({stats['redirect_rate']} %)"],
                ["Erreurs client (4xx)", f"{stats['client_error_requests']} ({stats['client_error_rate']} %)"],
                ["Erreurs serveur (5xx)", f"{stats['server_error_requests']} ({stats['server_error_rate']} %)"],
                ["Volume total transféré", stats["total_transferred_human"]],
                ["Taille moyenne des réponses", stats["average_response_size_human"]],
                [
                    "Taille min / max des réponses",
                    f"{stats['min_response_size']} o / {stats['max_response_size']} o"
                    if stats.get("size_available")
                    else "Non disponible",
                ],
                [f"Débit moyen ({stats['interval_label']})", str(stats["average_requests_per_interval"])],
                ["Ressources distinctes demandées", str(stats["unique_resources"])],
            ]
            story.append(self._styled_table(s_rows, col_widths=[10.4 * cm, 7.0 * cm], has_header=True))
        story.append(Spacer(1, 8))

        # 4. Graphiques générés
        chart_images = self._render_charts_for_pdf(traffic_data, status_data, resource_data)
        if chart_images:
            story.append(Paragraph("4. Visualisations clés", h1_style))
            for caption, img_bytes in chart_images:
                story.append(Paragraph(self._esc(caption), h2_style))
                img = Image(io.BytesIO(img_bytes), width=16.5 * cm, height=7.0 * cm)
                story.append(img)
                story.append(Spacer(1, 6))

        story.append(PageBreak())

        # 5. Interprétations analytiques
        story.append(Paragraph("5. Synthèse et interprétations", h1_style))
        story.append(Paragraph(self._esc(interp.get("executive_summary", "")), body_style))
        for sec in interp.get("sections", []):
            story.append(Paragraph(self._esc(sec["title"]), h2_style))
            story.append(Paragraph(f"<b>Faits observés :</b> {self._esc(sec['observed_facts'])}", body_style))
            if sec.get("possible_explanations"):
                story.append(Paragraph(f"<b>Interprétations possibles :</b> {self._esc(sec['possible_explanations'])}", body_style))
            if sec.get("limitations"):
                story.append(Paragraph(f"<b>Limites :</b> {self._esc(sec['limitations'])}", small_style))

        # 6. Limites méthodologiques
        story.append(Paragraph("6. Limites méthodologiques des journaux HTTP", h1_style))
        for pt in interp.get("methodological_limitations", {}).get("points", []):
            story.append(Paragraph(f"<b>{self._esc(pt['concept'])} :</b> {self._esc(pt['explanation'])}", body_style))

        story.append(Spacer(1, 6))
        cmp_rows = [
            ["Informations présentes dans les logs", "Limites / Informations absentes"],
            [
                "Horodatage, méthode HTTP, URL demandée, code de statut (200, 404, 500...), taille de réponse",
                "Clics dans l'interface, profondeur de défilement (scroll), saisies dans les formulaires",
            ],
            [
                "Adresse IP pseudonymisée (HMAC-SHA256), Referer et User-Agent (selon le format)",
                "Identité humaine réelle et décompte exact de visiteurs uniques (effets NAT/proxy, IP dynamique)",
            ],
            [
                "Volume technique de requêtes et bande passante estimée côté serveur",
                "Temps de lecture réel à l'écran, rendu visuel ou erreurs JavaScript côté navigateur",
            ],
        ]
        story.append(self._styled_table(cmp_rows, col_widths=[8.7 * cm, 8.7 * cm], has_header=True))

        # 7. Conclusion
        story.append(Paragraph("7. Conclusion", h1_style))
        story.append(Paragraph(self._esc(interp.get("conclusion", "")), body_style))

        doc.build(story)
        return buffer.getvalue()

    def _esc(self, text: Any) -> str:
        s = str(text if text is not None else "")
        return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

    def _styled_table(self, rows: list[list[str]], col_widths: list[float], has_header: bool = False) -> Table:
        styles = getSampleStyleSheet()
        header_style = ParagraphStyle(
            "TblHeader",
            parent=styles["BodyText"],
            fontName="Helvetica-Bold",
            fontSize=8.5,
            leading=11.5,
            textColor=colors.white,
        )
        label_style = ParagraphStyle(
            "TblLabel",
            parent=styles["BodyText"],
            fontName="Helvetica-Bold",
            fontSize=8.5,
            leading=11.5,
            textColor=colors.HexColor("#18181b"),
        )
        cell_style = ParagraphStyle(
            "TblCell",
            parent=styles["BodyText"],
            fontName="Helvetica",
            fontSize=8.5,
            leading=11.5,
            textColor=colors.HexColor("#27272a"),
        )

        wrapped_rows = []
        for r_idx, row in enumerate(rows):
            wrapped_row = []
            for c_idx, cell in enumerate(row):
                if has_header and r_idx == 0:
                    st = header_style
                elif not has_header and c_idx == 0:
                    st = label_style
                else:
                    st = cell_style
                wrapped_row.append(Paragraph(self._esc(cell), st))
            wrapped_rows.append(wrapped_row)

        tbl = Table(wrapped_rows, colWidths=col_widths, repeatRows=1 if has_header else 0)
        style_cmds = [
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#d4d4d8")),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]
        if has_header:
            style_cmds.extend(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#18181b")),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#fafafa")]),
                ]
            )
        else:
            style_cmds.extend(
                [
                    ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f4f4f5")),
                ]
            )
        tbl.setStyle(TableStyle(style_cmds))
        return tbl

    def _render_charts_for_pdf(
        self,
        traffic_data: dict[str, Any],
        status_data: dict[str, Any],
        resource_data: dict[str, Any],
    ) -> list[tuple[str, bytes]]:
        images: list[tuple[str, bytes]] = []

        # Graphique 1 : Évolution du trafic (palette neutre + émeraude / ambre / cramoisi, sans bleu)
        timeline = traffic_data.get("timeline", [])
        if timeline:
            fig, ax = plt.subplots(figsize=(8.2, 3.3), dpi=140)
            labels = [pt["label"] for pt in timeline]
            reqs = [pt["requests"] for pt in timeline]
            errs = [pt["errors_total"] for pt in timeline]
            ax.plot(range(len(labels)), reqs, marker="o", markersize=3, linewidth=2, color="#059669", label="Requêtes totales")
            ax.plot(range(len(labels)), errs, marker="s", markersize=3, linewidth=1.6, color="#e11d48", label="Erreurs (4xx+5xx)")
            step = max(1, len(labels) // 8)
            ax.set_xticks(range(0, len(labels), step))
            ax.set_xticklabels([labels[i] for i in range(0, len(labels), step)], rotation=25, ha="right", fontsize=8)
            ax.set_ylabel("Requêtes", fontsize=9)
            ax.set_title("Évolution temporelle du trafic et des erreurs", fontsize=10, fontweight="bold")
            ax.grid(True, linestyle="--", alpha=0.35)
            ax.legend(fontsize=8)
            fig.tight_layout()
            buf = io.BytesIO()
            fig.savefig(buf, format="png")
            plt.close(fig)
            images.append(("Évolution du trafic dans le temps", buf.getvalue()))

        # Graphique 2 : Statuts HTTP & Top ressources côte à côte
        classes = status_data.get("class_comparison", [])
        top_urls = resource_data.get("top_urls", [])[:6]
        if classes or top_urls:
            fig, axes = plt.subplots(1, 2, figsize=(8.4, 3.4), dpi=140)
            if classes:
                c_labels = [c["status_class"] for c in classes]
                c_vals = [c["count"] for c in classes]
                palette = {"2xx": "#10b981", "3xx": "#a855f7", "4xx": "#f59e0b", "5xx": "#e11d48", "1xx": "#71717a"}
                bar_colors = [palette.get(lbl, "#059669") for lbl in c_labels]
                axes[0].bar(c_labels, c_vals, color=bar_colors)
                axes[0].set_title("Classes de statuts HTTP", fontsize=9.5, fontweight="bold")
                axes[0].set_ylabel("Requêtes", fontsize=8)
                axes[0].grid(axis="y", linestyle="--", alpha=0.3)
            else:
                axes[0].axis("off")

            if top_urls:
                u_labels = [u["url"][:26] + ("…" if len(u["url"]) > 26 else "") for u in reversed(top_urls)]
                u_vals = [u["requests"] for u in reversed(top_urls)]
                axes[1].barh(u_labels, u_vals, color="#059669")
                axes[1].set_title("Ressources les plus demandées", fontsize=9.5, fontweight="bold")
                axes[1].set_xlabel("Requêtes", fontsize=8)
                axes[1].tick_params(axis="y", labelsize=7.5)
                axes[1].grid(axis="x", linestyle="--", alpha=0.3)
            else:
                axes[1].axis("off")

            fig.tight_layout()
            buf = io.BytesIO()
            fig.savefig(buf, format="png")
            plt.close(fig)
            images.append(("Distribution des statuts HTTP et principales ressources", buf.getvalue()))

        return images
