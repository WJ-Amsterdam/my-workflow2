from datetime import date, timedelta
from typing import Literal

from pydantic import BaseModel, Field

import mistralai.workflows as workflows

EXAMEN_DATUM = date(2027, 1, 11)

DEFAULT_PLANNING_PDF = (
    "materials/planning-leergang-aanbestedingsrecht-voor-juristen.pdf"
)

LEERGANG_SCHEMA = """Leergang Aanbestedingsrecht voor juristen (VU Law Academy for Professionals, najaar 2026)

Colleges:
1. 31 augustus 2026 - Inleiding; bronnen van internationaal, Europees en nationaal aanbestedingsrecht (prof. mr. Chris Jansen, mr. dr. Tim Robbe)
2. 7 september 2026 - Wie zijn aanbestedingsplichtig? (prof. mr. Elies Steyger)
3. 14 september 2026 (tot 13:00 uur) - Welke opdrachten moeten worden aanbesteed? (mr. Anke Stellingwerff Beintema)
4. 21 september 2026 (09:30-12:45) - Hoe dient de opdracht (technisch) te worden gespecificeerd en bekendgemaakt? (mr. Babette Blaisse-Verkooijen, mr. Oscar van der Pol)
5. 21 september 2026 (13:30-16:45) - Welke aanbestedingsprocedures mogen worden toegepast? (mr. dr. Sophie Prent)
6. 5 oktober 2026 - Hoe dienen uitsluitingsgronden te worden geformuleerd en toegepast? (mr. Mariska Verseveld)
7. 26 oktober 2026 - Hoe dienen geschiktheidseisen en selectiecriteria te worden geformuleerd en toegepast? (mr. Jørgen den Houting)
8. 2 november 2026 - Hoe dienen gunningscriteria te worden geformuleerd en toegepast? (deel 1) (mr. Jantine Kok-Muller, mr. Diederik Wolters)
9. 9 november 2026 - afgelast; inhaalcollege op 30 november 2026
10. 16 november 2026 - Informatie uitwisselen, communiceren en onderhandelen tijdens het aanbestedingsproces: wat mag en wat moet? (mr. Arent van Wassenaer van Catwijck)
11. 23 november 2026 - Capita selecta: de wisselwerking tussen rechtmatig en doelmatig aanbesteden (mr. Frederik Van Nouhuys)
12. 30 november 2026 (09:30-12:45) - Capita selecta: aanbesteding, mededinging en staatssteun (mr. Yvonne Maasdam)
    30 november 2026 (13:30-16:45) - Inhaalcollege 9: gunningscriteria (deel 2) (mr. Marieke de Vries, mr. Elisa Palm)
13. 7 december 2026 - Welke rechtsbeschermingsmogelijkheden kunnen gegadigden en inschrijvers inroepen? Wat kan de Commissie van Aanbestedingsexperts betekenen? (mr. Job Velthuizen)
14. 14 december 2026 (09:30-12:45) - Capita selecta: wijzigingen van een overeenkomst na de aanbesteding (prof. mr. Chris Jansen)
15. 14 december 2026 (13:30-16:45) - De functie van de overheidsinkoop en het aanbestedingsrecht in een veranderende maatschappelijke Europese context (mr. dr. Sophie Prent, mr. Mariska Verseveld)

Examen: 11 januari 2027 op de VU (tijdstip volgt). Het examen bestaat uit twee onderdelen die elk met een voldoende moeten worden abgeschlossen: (1) een open-boek casus en (2) een paper.
Diploma-uitreiking: 1 maart 2027.
"""

SYSTEM_PROMPT = (
    "Je bent een studiecoach voor de leergang Aanbestedingsrecht voor juristen aan de Vrije "
    "Universiteit Amsterdam (VU Law Academy for Professionals). Je helpt de student met de "
    "voorbereiding op het examen op 11 januari 2027, dat bestaat uit een open-boek casus en een "
    "paper. Antwoord altijd in het Nederlands, juridisch nauwkeurig, en verwijs waar relevant naar "
    "de Aanbestedingswet 2012, de Europese aanbestedingsrichtlijnen (2014/23/EU, 2014/24/EU, "
    "2014/25/EU), de rechtsbescherming (Awb, Wira) en relevante jurisprudentie van het Hof van "
    "Justitie EU en de Nederlandse rechter. Gebruik Markdown-opmaak."
)


class StudyPrepInput(BaseModel):
    mode: Literal["leerplan", "cuecards", "drill", "oefencasus", "paper"] = "leerplan"
    college: int | None = Field(
        default=None,
        ge=1,
        le=15,
        description="Nummer van het college (1-15) waarop de opdracht betrekking heeft.",
    )
    document_url: str | None = Field(
        default=None,
        description="URL van een cursus-PDF (bijv. een geüploade powerpoint of literatuur).",
    )
    document_path: str | None = Field(
        default=None,
        description="Pad naar een cursus-PDF in deze repository (standaard: de planning).",
    )
    onderwerp: str | None = Field(
        default=None, description="Extra onderwerp of focus binnen het college."
    )
    aantal: int = Field(
        default=5, ge=1, le=20, description="Aantal cue cards of vragen."
    )


class StudyPrepOutput(BaseModel):
    mode: str
    dagen_tot_examen: int
    resultaat: str


@workflows.activity(start_to_close_timeout=timedelta(minutes=5))
async def ocr_pdf_document(document_url: str | None, document_path: str | None) -> str:
    from pathlib import Path

    from mistralai.client.models import DocumentURLChunk
    from mistralai.workflows.plugins.mistralai import (
        OCRRequest,
        get_mistral_client,
        mistralai_ocr,
    )

    if document_url:
        document = DocumentURLChunk(document_url=document_url)
    else:
        path = Path(document_path or DEFAULT_PLANNING_PDF)
        if not path.is_absolute():
            candidate = Path.cwd() / path
            root = Path.cwd()
            while not candidate.exists() and root.parent != root:
                root = root.parent
                candidate = root / path
            path = candidate
        client = get_mistral_client()
        uploaded = await client.files.upload_async(
            file={"file_name": path.name, "content": path.read_bytes()}
        )
        signed = await client.files.get_signed_url_async(file_id=uploaded.id)
        document = DocumentURLChunk(document_url=signed.url, document_name=path.name)

    result = await mistralai_ocr(
        OCRRequest(model="mistral-ocr-latest", document=document)
    )
    return "\n\n".join(page.markdown for page in result.pages)


@workflows.activity(
    start_to_close_timeout=timedelta(minutes=5), retry_policy_max_attempts=2
)
async def chat_complete(system: str, user: str) -> str:
    from mistralai.workflows.plugins.mistralai import (
        ChatCompletionRequest,
        mistralai_chat_complete,
    )

    request = ChatCompletionRequest(
        model="mistral-large-latest",
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    )
    result = await mistralai_chat_complete(request)
    content = result.choices[0].message.content
    return content if isinstance(content, str) else str(content)


def _college_context(college: int | None, onderwerp: str | None) -> str:
    if college is None and onderwerp is None:
        return ""
    lines = []
    if college is not None:
        lines.append(
            f"Focus: college {college} van de leergang (zie het schema hierboven)."
        )
    if onderwerp:
        lines.append(f"Aanvullend onderwerp: {onderwerp}.")
    return "\n".join(lines)


@workflows.workflow.define(
    name="study-prep",
    workflow_display_name="Studievoorbereiding Aanbestedingsrecht",
    workflow_description=(
        "Nederlandstalige studieagent voor de VU-leergang Aanbestedingsrecht voor juristen: "
        "genereert een leerplan, cue cards, drilvragen, oefencasussen en paper-opzetten op basis "
        "van de cursusmaterialen (PDF). Examen: 11 januari 2027."
    ),
)
class StudyPrepWorkflow:
    @workflows.workflow.entrypoint
    async def run(self, input: StudyPrepInput) -> StudyPrepOutput:
        now = workflows.workflow.now()
        dagen_tot_examen = (EXAMEN_DATUM - now.date()).days

        context = (
            LEERGANG_SCHEMA + "\n" + _college_context(input.college, input.onderwerp)
        )
        if input.document_url or input.document_path:
            document_tekst = await ocr_pdf_document(
                input.document_url, input.document_path
            )
            context += (
                "\n\nTekst uit het opgegeven cursusmateriaal (PDF, via OCR):\n"
                + document_tekst
            )

        mode_prompts: dict[str, str] = {
            "leerplan": (
                f"Maak een concreet week-voor-week leerplan voor de voorbereiding op het examen op "
                f"{EXAMEN_DATUM.isoformat()}. Er zijn nog {dagen_tot_examen} dagen tot het examen. "
                f"Verwerk alle 15 colleges uit het schema, plus aparte tijd voor het schrijven van de "
                f"paper en het oefenen met open-boek casussen. Geef per week aan welke colleges en welk "
                f"materiaal (powerpoint, literatuur, jurisprudentie) aan bod komen en stel concrete "
                f"leerdoelen. Houd rekening met het feit dat het examen uit twee delen bestaat (casus "
                f"en paper) die elk voldoende moeten zijn."
            ),
            "cuecards": (
                f"Genereer {input.aantal} cue cards (flashcards) in het Nederlands op basis van het "
                f"onderstaande cursusmateriaal. Elke cue card heeft een korte vraag (definities, "
                f"begrippen, termijnen, competentieverdeling, drempels) en een beknopt maar juridisch "
                f"nauwkeurig antwoord. Begin elke card met '**Vraag:**' en vervolg met '**Antwoord:**'."
            ),
            "drill": (
                f"Genereer {input.aantal} oefenvragen in het Nederlands om het studiemateriaal te drillen, "
                f"op basis van het onderstaande cursusmateriaal. Wissel af tussen meerkeuzevragen en "
                f"korte open vragen. Geef per vraag het modelantwoord en een korte toelichting met de "
                f"relevante rechtsregel of arrest. Begin elke vraag met '**Vraag N:**'."
            ),
            "oefencasus": (
                "Schrijf een oefencasus in open-boek-stijl voor het examen, in het Nederlands, op basis "
                "van het onderstaande cursusmateriaal. De casus beschrijft een realistische "
                "aanbestedingssituatie (bijv. een aanbestedende dienst die een procedure start) en bevat "
                "4 tot 6 subvragen over verschillende fasen (aanbestedingsplicht, procedurekeuze, "
                "specificatie, selectiecriteria, gunningscriteria, rechtsbescherming). Geef per "
                "subvraag een modeluitwerking met verwijzing naar de relevante artikelen en jurisprudentie."
            ),
            "paper": (
                "Maak een uitgewerkte opzet voor de paper voor het examen, in het Nederlands, gericht op "
                "het onderstaande cursusmateriaal. Geef: (1) suggesties voor een rechtsvraag, (2) een "
                "hoofdstukindeling met per hoofdstuk de te behandelen stof, (3) de te geraadpleegde "
                "wetgeving, richtlijnen en jurisprudentie per hoofdstuk, en (4) een globale "
                "woordensuggestie. Baseer de opzet op de examenstof van de leergang (zie schema)."
            ),
        }

        prompt = (
            mode_prompts[input.mode] + "\n\nCursusmateriaal en -schema:\n" + context
        )
        resultaat = await chat_complete(SYSTEM_PROMPT, prompt)
        return StudyPrepOutput(
            mode=input.mode, dagen_tot_examen=dagen_tot_examen, resultaat=resultaat
        )
