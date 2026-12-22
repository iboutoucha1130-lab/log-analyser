"""Moteur d'interprétation dynamique en français fondé sur les indicateurs calculés."""

from __future__ import annotations

from typing import Any


class InterpretationEngine:
    """Produit des interprétations concises, factuelles et adaptées aux données réelles."""

    def generate(
        self,
        stats: dict[str, Any],
        status_data: dict[str, Any],
        resource_data: dict[str, Any],
        traffic_data: dict[str, Any],
        ua_data: dict[str, Any],
        quality_summary: dict[str, Any],
        format_info: dict[str, Any],
        filters_applied: dict[str, Any] | None = None,
        unfiltered_total: int | None = None,
    ) -> dict[str, Any]:
        """Génère les 9 sections d'analyse, le résumé exécutif, les limites et la conclusion."""
        if stats.get("empty"):
            empty_msg = (
                "Aucune entrée valide ne correspond aux critères sélectionnés. "
                "Aucune interprétation quantitative ne peut être établie sur un sous-ensemble vide."
            )
            return {
                "empty": True,
                "executive_summary": empty_msg,
                "sections": [],
                "methodological_limitations": self._methodological_section(),
                "conclusion": empty_msg,
            }

        sections = [
            self._interpret_general_traffic(stats, format_info, filters_applied, unfiltered_total),
            self._interpret_http_status(stats, status_data),
            self._interpret_resources(stats, resource_data),
            self._interpret_traffic_evolution(stats, traffic_data),
            self._interpret_peaks_and_lows(traffic_data),
            self._interpret_response_sizes(stats),
            self._interpret_user_agents(ua_data),
            self._interpret_data_quality(quality_summary),
            self._interpret_anomalies(traffic_data),
        ]

        filter_note = ""
        if filters_applied and unfiltered_total is not None:
            filter_note = f" (sous-ensemble filtré sur {unfiltered_total} requêtes valides au total)"

        err_total = round(stats["client_error_rate"] + stats["server_error_rate"], 2)
        if stats["server_error_requests"] > 0:
            health_phrase = (
                f"Les erreurs serveur 5xx ({stats['server_error_requests']} req., {stats['server_error_rate']} %) "
                "nécessitent une vérification applicative."
            )
        elif err_total >= 10.0:
            health_phrase = (
                f"La proportion d'erreurs client 4xx ({stats['client_error_rate']} %) est élevée sur cet extrait."
            )
        else:
            health_phrase = "Aucune défaillance serveur 5xx n'a été relevée."

        executive_summary = (
            f"Sur {stats['time_range']['duration_human']}, {stats['total_requests']} requête(s) HTTP "
            f"valide(s){filter_note} ciblent {stats['unique_resources']} ressource(s) distincte(s). "
            f"Les réponses 2xx représentent {stats['success_rate']} % du trafic, les erreurs 4xx "
            f"{stats['client_error_rate']} % et les erreurs 5xx {stats['server_error_rate']} %. "
            f"{health_phrase}"
        )

        conclusion = self._build_conclusion(stats, status_data, quality_summary, traffic_data, filters_applied)

        return {
            "empty": False,
            "executive_summary": executive_summary,
            "sections": sections,
            "methodological_limitations": self._methodological_section(),
            "conclusion": conclusion,
        }

    def _interpret_general_traffic(
        self,
        stats: dict[str, Any],
        format_info: dict[str, Any],
        filters_applied: dict[str, Any] | None = None,
        unfiltered_total: int | None = None,
    ) -> dict[str, Any]:
        total = stats["total_requests"]
        success_rate = stats["success_rate"]
        avg_int = stats["average_requests_per_interval"]
        unit = stats["interval_unit"]
        resources = stats["unique_resources"]
        clients = stats["unique_anonymized_clients"]

        facts = (
            f"{total} requête(s) HTTP valide(s) analysée(s) (format {format_info.get('format_label', 'HTTP')}), "
            f"réparties sur {resources} ressource(s) distincte(s), soit {avg_int} req/{unit} en moyenne sur la plage couverte. "
            f"Le taux de réponses 2xx s'établit à {success_rate} %."
        )
        if filters_applied and unfiltered_total is not None:
            facts += f" Filtrage actif : {total} requête(s) retenue(s) sur {unfiltered_total}."
        if clients > 0:
            facts += f" {clients} identifiant(s) client(s) anonymisé(s) distinct(s) ont émis ces requêtes."

        if success_rate >= 90.0:
            explanations = (
                f"Avec {success_rate} % de réponses 2xx, le service répond de manière majoritairement nominale aux "
                "sollicitations observées (pages, actifs statiques, endpoints API ou appels automatisés)."
            )
        elif success_rate >= 70.0:
            explanations = (
                f"Un taux de succès de {success_rate} % traduit une part non négligeable de redirections ou d'erreurs "
                f"(4xx : {stats['client_error_rate']} %, 5xx : {stats['server_error_rate']} %) qu'il convient d'examiner par statut."
            )
        else:
            explanations = (
                f"La proportion limitée de réponses 2xx ({success_rate} %) indique un trafic fortement marqué par "
                f"des réponses en erreur ou redirection (4xx : {stats['client_error_rate']} %, 5xx : {stats['server_error_rate']} %)."
            )

        limitations = (
            "Une requête HTTP correspond à un échange client-serveur (document, CSS, JS, image ou appel API) "
            "et ne doit pas être assimilée à une page vue ni à un visiteur humain unique."
        )
        return {
            "id": "general_traffic",
            "title": "1. Trafic général",
            "observed_facts": facts,
            "possible_explanations": explanations,
            "limitations": limitations,
        }

    def _interpret_http_status(self, stats: dict[str, Any], status_data: dict[str, Any]) -> dict[str, Any]:
        total = stats["total_requests"]
        s2 = stats["successful_requests"]
        s3 = stats["redirect_requests"]
        s4 = stats["client_error_requests"]
        s5 = stats["server_error_requests"]

        top_codes = status_data.get("status_distribution", [])[:3]
        top_codes_str = ", ".join(f"{c['code']} ({c['count']} req., {c['percentage']} %)" for c in top_codes)

        key_map = {item["code"]: item for item in status_data.get("key_codes_present", [])}
        specific_notes = []
        if 404 in key_map:
            c404 = key_map[404]
            urls_404 = ", ".join(u["url"] for u in c404["top_urls"][:3])
            specific_notes.append(
                f"Les réponses 404 ({c404['count']} req., {c404['percentage']} %) concernent notamment : {urls_404}."
            )
        if any(k in key_map for k in (500, 502, 503)):
            err5 = sum(key_map[k]["count"] for k in (500, 502, 503) if k in key_map)
            specific_notes.append(f"{err5} erreur(s) serveur 500/502/503 ont été enregistrées.")

        facts = (
            f"Sur {total} requêtes : {s2} succès 2xx ({stats['success_rate']} %), "
            f"{s3} redirections 3xx ({stats['redirect_rate']} %), {s4} erreurs client 4xx ({stats['client_error_rate']} %) "
            f"et {s5} erreurs serveur 5xx ({stats['server_error_rate']} %). "
            f"Codes dominants : {top_codes_str}."
        )
        if specific_notes:
            facts += " " + " ".join(specific_notes)

        explanation_parts = []
        if s4 > 0:
            if 404 in key_map and (401 in key_map or 403 in key_map):
                explanation_parts.append(
                    "Les erreurs 4xx combinent des ressources introuvables (404 : liens rompus ou sondes) et des refus d'accès/authentification (401/403)."
                )
            elif 404 in key_map:
                explanation_parts.append(
                    "Les erreurs 404 peuvent provenir de liens obsolètes, d'erreurs de saisie ou d'explorations automatisées de chemins inexistants."
                )
            else:
                explanation_parts.append(
                    "Les codes 4xx signalent des requêtes rejetées par le serveur (syntaxe invalide, droits insuffisants ou quota)."
                )
        if s3 > 0:
            explanation_parts.append(
                "Les codes 3xx correspondent à des redirections (migration d'URL, HTTP vers HTTPS) ou à la validation de cache (304)."
            )
        if s5 > 0:
            explanation_parts.append(
                "Les codes 5xx indiquent un défaut de traitement côté serveur ou une indisponibilité d'un service amont."
            )
        if not explanation_parts:
            explanation_parts.append(
                "L'intégralité des réponses observées appartient à la classe 2xx, sans erreur client ni erreur serveur sur cet extrait."
            )

        limitations = (
            "Un code HTTP décrit le résultat réseau de la requête mais pas la trace applicative interne d'une erreur 5xx "
            "ni l'origine exacte (utilisateur ou script) d'un appel 4xx."
        )
        return {
            "id": "http_status",
            "title": "2. Distribution des codes de statut HTTP",
            "observed_facts": facts,
            "possible_explanations": " ".join(explanation_parts),
            "limitations": limitations,
        }

    def _interpret_resources(self, stats: dict[str, Any], resource_data: dict[str, Any]) -> dict[str, Any]:
        top_urls = resource_data.get("top_urls", [])
        if not top_urls:
            return {
                "id": "top_resources",
                "title": "3. Ressources les plus demandées",
                "observed_facts": "Aucune URL exploitable n'a été extraite.",
                "possible_explanations": "",
                "limitations": "",
            }

        top1 = top_urls[0]
        top3_str = ", ".join(f"{u['url']} ({u['requests']} req., {u['percentage']} %)" for u in top_urls[:3])
        conc = resource_data.get("concentration_top5_pct", 0.0)
        err_res = resource_data.get("error_resources", [])

        facts = (
            f"Sur {stats['unique_resources']} ressource(s) distincte(s), « {top1['url']} » arrive en tête avec "
            f"{top1['requests']} requête(s) ({top1['percentage']} %). Top 3 : {top3_str}. "
            f"Les 5 premières URLs concentrent {conc} % du volume total."
        )
        if err_res:
            facts += f" Ressource la plus touchée par les erreurs : « {err_res[0]['url']} » ({err_res[0]['errors']} erreur(s))."

        if conc >= 60.0:
            explanations = (
                f"La concentration est marquée ({conc} % sur 5 URLs), profil fréquent lorsqu'une page d'entrée, "
                "un endpoint API principal ou des fichiers statiques partagés captent la majorité des appels."
            )
        else:
            explanations = (
                f"La charge est relativement répartie ({conc} % sur le top 5), traduisant un accès diversifié "
                "à plusieurs pages ou endpoints distincts."
            )

        limitations = (
            "Un volume élevé sur une URL ne reflète pas nécessairement l'intérêt éditorial : il peut s'agir "
            "d'appels automatisés, de sondes de santé (/health) ou de ressources techniques incluses dans plusieurs pages."
        )
        return {
            "id": "top_resources",
            "title": "3. Ressources les plus demandées",
            "observed_facts": facts,
            "possible_explanations": explanations,
            "limitations": limitations,
        }

    def _interpret_traffic_evolution(self, stats: dict[str, Any], traffic_data: dict[str, Any]) -> dict[str, Any]:
        gran = traffic_data.get("granularity", "heure")
        buckets = traffic_data.get("bucket_count", 0)
        active_buckets = traffic_data.get("active_bucket_count", buckets)
        mean_b = traffic_data.get("mean_requests_per_bucket", 0.0)
        duration_sec = stats.get("time_range", {}).get("duration_seconds", 0.0)

        facts = (
            f"Du {stats['time_range']['start']} au {stats['time_range']['end']}, l'agrégation par {gran} "
            f"couvre {buckets} intervalle(s) ({active_buckets} actif(s)), pour une moyenne globale de {mean_b} req/{gran}."
        )
        by_hour = traffic_data.get("by_hour", [])
        if by_hour and active_buckets > 1:
            busiest_hour = max(by_hour, key=lambda h: h["requests"])
            if busiest_hour["requests"] > 0:
                facts += f" La tranche horaire la plus chargée est {busiest_hour['label']} ({busiest_hour['requests']} req.)."

        if duration_sec < 3 * 3600:
            explanations = (
                "La fenêtre observée est inférieure à 3 heures ; les variations visibles reflètent des rafales "
                "ponctuelles ou des séquences de requêtes rapprochées plutôt qu'un cycle journalier."
            )
        elif duration_sec < 7 * 86400:
            explanations = (
                "Sur une échelle de quelques heures à quelques jours, la courbe met en évidence les plages horaires "
                "d'activité soutenue et les périodes creuses (nuit, hors heures ouvrées)."
            )
        else:
            explanations = (
                "Sur plusieurs jours ou semaines, l'agrégation journalière permet de repérer la régularité "
                "hebdomadaire, les journées de pointe et les éventuels changements de régime."
            )

        limitations = (
            "Les tendances observées restent strictement circonscrites à la plage horaire du fichier importé "
            "et aux éventuels filtres actifs."
        )
        return {
            "id": "traffic_evolution",
            "title": "4. Évolution du trafic dans le temps",
            "observed_facts": facts,
            "possible_explanations": explanations,
            "limitations": limitations,
        }

    def _interpret_peaks_and_lows(self, traffic_data: dict[str, Any]) -> dict[str, Any]:
        peaks = traffic_data.get("peaks", [])
        lows = traffic_data.get("low_periods", [])
        if not peaks:
            return {
                "id": "traffic_peaks",
                "title": "5. Pics de trafic et périodes creuses",
                "observed_facts": "Données temporelles insuffisantes pour identifier des pics ou périodes creuses.",
                "possible_explanations": "",
                "limitations": "",
            }

        top_peak = peaks[0]
        low = lows[0] if lows else None
        facts = (
            f"Le pic maximal atteint {top_peak['requests']} requête(s) sur l'intervalle {top_peak['label']} "
            f"({top_peak['ratio_vs_mean']}× la moyenne globale par intervalle)."
        )
        if low:
            facts += f" L'intervalle actif le plus calme compte {low['requests']} requête(s) ({low['label']})."

        if top_peak["ratio_vs_mean"] >= 2.5 and top_peak["requests"] >= 5:
            explanations = (
                f"Le rapport pic/moyenne ({top_peak['ratio_vs_mean']}×) signale une concentration ponctuelle marquée, "
                "pouvant correspondre à une salve d'appels API, un script automatisé ou un afflux simultané."
            )
        else:
            explanations = (
                "L'écart entre le pic et la moyenne reste modéré, sans rupture brutale de charge sur les intervalles actifs."
            )

        limitations = (
            "Les journaux d'accès seuls ne permettent pas de relier un pic à sa cause métier ou système "
            "(déploiement, redémarrage, tâche planifiée) sans croisement avec les métriques serveur."
        )
        return {
            "id": "traffic_peaks",
            "title": "5. Pics de trafic et périodes creuses",
            "observed_facts": facts,
            "possible_explanations": explanations,
            "limitations": limitations,
        }

    def _interpret_response_sizes(self, stats: dict[str, Any]) -> dict[str, Any]:
        if not stats.get("size_available"):
            return {
                "id": "response_size",
                "title": "6. Taille des réponses et volume transféré",
                "observed_facts": "Aucune taille de réponse numérique valide n'est disponible dans ce jeu de données.",
                "possible_explanations": "Le format utilisé omet la taille ou renseigne '-' sur l'ensemble des entrées.",
                "limitations": "Le volume transféré ne peut pas être estimé sans cette métrique.",
            }

        avg_val = stats["average_response_size"] or 0.0
        med_val = stats["median_response_size"] or 0.0
        facts = (
            f"Volume cumulé : {stats['total_transferred_human']} ({stats['total_transferred_bytes']} octets) "
            f"sur {stats['size_valid_count']} réponse(s) renseignée(s). Moyenne : {stats['average_response_size_human']} ; "
            f"médiane : {med_val:.0f} o (min : {stats['min_response_size']} o, max : {stats['max_response_size']} o)."
        )

        if med_val > 0 and avg_val > med_val * 1.5:
            explanations = (
                "La moyenne dépasse nettement la médiane : quelques réponses volumineuses (documents, bundles ou images) "
                "tirent la moyenne vers le haut tandis que la majorité des réponses reste légère."
            )
        else:
            explanations = (
                "La moyenne et la médiane restent du même ordre de grandeur, ce qui indique des tailles de réponse "
                "relativement homogènes sur cet échantillon."
            )

        limitations = (
            "Les logs enregistrent généralement la taille du corps de réponse hors en-têtes HTTP et sans confirmer "
            "que le client a reçu l'intégralité du transfert."
        )
        return {
            "id": "response_size",
            "title": "6. Taille des réponses et volume transféré",
            "observed_facts": facts,
            "possible_explanations": explanations,
            "limitations": limitations,
        }

    def _interpret_user_agents(self, ua_data: dict[str, Any]) -> dict[str, Any]:
        if not ua_data.get("available"):
            return {
                "id": "user_agents",
                "title": "7. Distribution des User-Agents",
                "observed_facts": ua_data.get("reason", "Champ User-Agent absent."),
                "possible_explanations": "Ce format de journal n'inclut pas l'en-tête User-Agent.",
                "limitations": "Aucune ventilation par navigateur, système ou robot n'est calculable.",
            }

        top_b = ua_data["browsers"][0] if ua_data.get("browsers") else None
        top_os = ua_data["operating_systems"][0] if ua_data.get("operating_systems") else None
        bots_pct = ua_data.get("bots_percentage", 0.0)
        bots_tot = ua_data.get("bots_total", 0)
        missing_ua = ua_data.get("missing_ua_count", 0)

        facts = f"Sur {ua_data['total_with_ua']} requête(s) dotée(s) d'un User-Agent"
        if missing_ua > 0:
            facts += f" ({missing_ua} requête(s) sans User-Agent)"
        facts += ", "
        if top_b:
            facts += f"la signature dominante est « {top_b['browser']} » ({top_b['count']} req., {top_b['percentage']} %). "
        if top_os:
            facts += f"Système le plus déclaré : {top_os['os']} ({top_os['percentage']} %). "
        facts += f"Robots et outils automatisés déclarés : {bots_tot} req. ({bots_pct} %)."

        if bots_tot == 0:
            explanations = (
                "Aucun robot d'indexation ou script client connu ne s'est déclaré dans les en-têtes User-Agent analysés."
            )
        else:
            bot_names = ", ".join(b["bot"] for b in ua_data.get("bots", [])[:3])
            explanations = (
                f"Les signatures automatisées détectées ({bot_names}) reflètent la présence d'indexeurs, "
                "de sondes de surveillance ou de clients HTTP programmés."
            )

        limitations = ua_data.get(
            "limitation_notice",
            "L'en-tête User-Agent est purement déclaratif et modifiable ; il ne certifie pas la nature humaine ou automatisée du client.",
        )
        return {
            "id": "user_agents",
            "title": "7. Distribution des User-Agents",
            "observed_facts": facts,
            "possible_explanations": explanations,
            "limitations": limitations,
        }

    def _interpret_data_quality(self, quality: dict[str, Any]) -> dict[str, Any]:
        orig = quality["total_original_lines"]
        valid = quality["valid_records"]
        discarded = quality["discarded_records"]
        rate = quality["cleaning_success_rate"]
        dups = quality["duplicates_detected"]
        missing = quality["records_with_missing_fields"]

        facts = (
            f"Sur {orig} ligne(s) lue(s), {valid} enregistrement(s) valide(s) ont été retenus ({rate} %). "
            f"{discarded} ligne(s) ont été écartée(s) (dont {dups} doublon(s) exact(s)), et {missing} entrée(s) "
            "valide(s) présentent au moins un champ optionnel absent."
        )

        if discarded == 0:
            explanations = (
                "Toutes les lignes du fichier respectent la syntaxe attendue, sans ligne corrompue ni doublon exact à écarter."
            )
        else:
            top_reason = quality.get("rejection_reasons", [{}])[0].get("reason", "lignes non conformes")
            explanations = (
                f"Les rejets proviennent principalement du motif suivant : « {top_reason} »."
            )

        limitations = (
            "La déduplication stricte compare les lignes brutes caractère par caractère ; sur un serveur journalisant "
            "à la seconde près, deux requêtes identiques légitimes émises dans la même seconde peuvent être écartées si l'option est active."
        )
        return {
            "id": "data_quality",
            "title": "8. Qualité des données et nettoyage",
            "observed_facts": facts,
            "possible_explanations": explanations,
            "limitations": limitations,
        }

    def _interpret_anomalies(self, traffic_data: dict[str, Any]) -> dict[str, Any]:
        anomalies = traffic_data.get("anomalies", [])
        if not anomalies:
            return {
                "id": "anomalies",
                "title": "9. Anomalies détectées",
                "observed_facts": (
                    "Aucune anomalie statistique (pic au-delà du seuil IQR, salve d'erreurs 5xx ou forte "
                    "concentration d'erreurs 4xx par client) n'a dépassé les seuils de détection."
                ),
                "possible_explanations": "La distribution temporelle et les taux d'erreur restent réguliers sur cet extrait.",
                "limitations": "Des anomalies lentes ou des dysfonctionnements applicatifs retournant HTTP 200 restent invisibles dans les logs d'accès.",
            }

        titles = "; ".join(f"{a['title']} ({a['metric']})" for a in anomalies[:4])
        facts = f"{len(anomalies)} signalement(s) détecté(s) : {titles}."
        explanations = (
            "Ces concentrations traduisent des ruptures locales du profil observé (indisponibilité temporaire, "
            "boucle d'appels ou exploration ciblée d'URLs inexistantes) à vérifier côté serveur."
        )
        limitations = (
            "Il s'agit d'indicateurs statistiques destinés au diagnostic, non d'une qualification définitive d'incident ou d'intrusion."
        )
        return {
            "id": "anomalies",
            "title": "9. Anomalies détectées",
            "observed_facts": facts,
            "possible_explanations": explanations,
            "limitations": limitations,
        }

    def _methodological_section(self) -> dict[str, Any]:
        return {
            "title": "Limites inhérentes aux journaux serveur HTTP",
            "points": [
                {
                    "concept": "Requête HTTP vs Page vue",
                    "explanation": (
                        "Une requête HTTP correspond au chargement d'une ressource unitaire (document, feuille de style, script, image ou API). "
                        "L'affichage d'une seule page génère fréquemment plusieurs dizaines de requêtes HTTP."
                    ),
                },
                {
                    "concept": "Absence de comptage exact des visiteurs uniques",
                    "explanation": (
                        "Sans marqueur applicatif ou cookie, une adresse IP (même anonymisée) ne permet pas d'identifier des individus : "
                        "un proxy ou NAT regroupe plusieurs utilisateurs sous une même IP, et un même appareil peut changer d'IP."
                    ),
                },
                {
                    "concept": "Périmètre des données observables",
                    "explanation": (
                        "Les logs enregistrent l'échange réseau (horodatage, client anonymisé, méthode, URL, statut, taille, Referer et User-Agent "
                        "selon le format), mais pas les interactions interface (clics, défilement, temps de lecture ou erreurs JavaScript client)."
                    ),
                },
                {
                    "concept": "Absence de sessionisation arbitraire",
                    "explanation": (
                        "Log Analyzer ne reconstruit pas de sessions utilisateur synthétiques lorsque la stabilité d'IP et les délais d'inactivité "
                        "ne peuvent pas être vérifiés dans les données brutes."
                    ),
                },
            ],
        }

    def _build_conclusion(
        self,
        stats: dict[str, Any],
        status_data: dict[str, Any],
        quality: dict[str, Any],
        traffic_data: dict[str, Any],
        filters_applied: dict[str, Any] | None = None,
    ) -> str:
        err_rate = status_data.get("total_error_rate", 0.0)
        s5 = stats.get("server_error_requests", 0)
        s4 = stats.get("client_error_requests", 0)
        anom_count = len(traffic_data.get("anomalies", []))

        parts = [
            f"Sur les {stats['total_requests']} requête(s) analysée(s) (conservation globale du jeu : {quality['cleaning_success_rate']} %), "
            f"{stats['success_rate']} % aboutissent en 2xx et {err_rate} % en erreur (4xx + 5xx)."
        ]
        if s5 > 0:
            parts.append(
                f"La priorité technique porte sur les {s5} erreur(s) serveur 5xx relevée(s), révélatrices d'un défaut côté backend ou passerelle."
            )
        elif s4 > 0 and err_rate >= 5.0:
            parts.append(
                f"Le volume d'erreurs client 4xx ({s4} req.) justifie de vérifier les URLs en échec et les clients les plus actifs."
            )
        else:
            parts.append("Le profil de réponses HTTP observé reste globalement sain sur cet extrait.")

        if anom_count > 0:
            parts.append(f"{anom_count} anomalie(s) statistique(s) ont été signalée(s) pour investigation ciblée.")
        if filters_applied:
            parts.append("Ces constats portent exclusivement sur le périmètre filtré.")
        return " ".join(parts)
