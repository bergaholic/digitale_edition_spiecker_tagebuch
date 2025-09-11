#!/usr/bin/env python3
"""
Digital Edition Generator for Johannes Spiecker's Diary
Processes TEI-XML to create multi-format digital edition with map and timeline.
"""

import xml.etree.ElementTree as ET
import json
import re
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass, field, asdict
from collections import defaultdict

TEI_NS = {'tei': 'http://www.tei-c.org/ns/1.0'}

# Manually added coordinates for places mentioned in the diary.
PLACE_COORDINATES = {
    "barmen": {"lat": 51.2667, "lon": 7.1833},
    "missionshaus": {"lat": 51.2650, "lon": 7.1800}, # Approx.
    "barmen-loh": {"lat": 51.2611, "lon": 7.1717},
    "hagen": {"lat": 51.3592, "lon": 7.4750},
    "guetersloh": {"lat": 51.9061, "lon": 8.3783},
    "johanneum": {"lat": 51.9080, "lon": 8.3800}, # Approx.
    "herford": {"lat": 52.1153, "lon": 8.6758},
    "vlissingen": {"lat": 51.4500, "lon": 3.5833},
    "finsbury-square": {"lat": 51.5213, "lon": -0.0864}, # London
    "waterloo-station": {"lat": 51.5032, "lon": -0.1122}, # London
    "madeira": {"lat": 32.6500, "lon": -16.9000},
    "cape-town": {"lat": -33.9249, "lon": 18.4241},
    "stellenbosch": {"lat": -33.9373, "lon": 18.8633},
    "swakopmund": {"lat": -22.6811, "lon": 14.5294},
    "luederitzbucht": {"lat": -26.6482, "lon": 15.1599},
    "windhuk": {"lat": -22.5609, "lon": 17.0832},
    "okahandja": {"lat": -21.9833, "lon": 16.9167},
    "wupperthal": {"lat": -32.2917, "lon": 19.2250},
    "saron": {"lat": -33.1750, "lon": 19.0333},
    "steinthal": {"lat": -33.1500, "lon": 19.1167}, # Approx. near Tulbagh
    "tulbagh": {"lat": -33.2861, "lon": 19.1389},
}

@dataclass
class Person:
    id: str
    name: str
    mentions: List[str] = field(default_factory=list)

@dataclass
class Place:
    id: str
    name: str
    mentions: List[str] = field(default_factory=list)

@dataclass
class DiaryEntry:
    id: str
    date: str
    date_formatted: str
    weekday: str
    content_raw: str
    content_html: str
    persons: List[str] = field(default_factory=list)
    places: List[str] = field(default_factory=list)
    themes: List[str] = field(default_factory=list)


class SpieckerEditionProcessor:
    def __init__(self, xml_path: str):
        self.xml_path = Path(xml_path)
        self.tree = None
        self.root = None
        self.entries: Dict[str, DiaryEntry] = {}
        self.persons: Dict[str, Person] = {}
        self.places: Dict[str, Place] = {}
        self.themes: Dict[str, int] = defaultdict(int)

    def load_xml(self):
        self.tree = ET.parse(self.xml_path)
        self.root = self.tree.getroot()

    def process_entries(self):
        entries_xml = self.root.findall('.//tei:div[@type="entry"]', TEI_NS)
        for entry_elem in entries_xml:
            entry_id = entry_elem.get('{http://www.w3.org/XML/1998/namespace}id', '')
            date_elem = entry_elem.find('.//tei:date', TEI_NS)
            if date_elem is not None:
                date_raw = date_elem.get('when', '')
                date_text = ''.join(date_elem.itertext())
                weekday = self._extract_weekday(date_text)
                date_formatted = self._format_date(date_raw)
                content_raw = self._extract_text(entry_elem)
                persons = self._extract_persons(entry_elem, entry_id)
                places = self._extract_places(entry_elem, entry_id)
                themes = self._extract_themes(content_raw)
                content_html = self._convert_to_html(entry_elem)
                self.entries[entry_id] = DiaryEntry(
                    id=entry_id, date=date_raw, date_formatted=date_formatted,
                    weekday=weekday, content_raw=content_raw, content_html=content_html,
                    persons=persons, places=places, themes=themes
                )

    def _extract_weekday(self, date_text: str) -> str:
        weekdays = ['Montag', 'Dienstag', 'Mittwoch', 'Donnerstag', 'Freitag', 'Samstag', 'Sonntag']
        return next((day for day in weekdays if day in date_text), '')

    def _format_date(self, date_raw: str) -> str:
        """Formats a YYYY-MM-DD string into a German date format."""
        GERMAN_MONTHS = [
            "Januar", "Februar", "März", "April", "Mai", "Juni",
            "Juli", "August", "September", "Oktober", "November", "Dezember"
        ]
        try:
            dt = datetime.strptime(date_raw, '%Y-%m-%d')
            day = dt.day
            month_name = GERMAN_MONTHS[dt.month - 1]
            year = dt.year
            return f"{day}. {month_name} {year}"
        except (ValueError, IndexError):
            return date_raw

    def _extract_text(self, elem) -> str:
        return '\n\n'.join([''.join(p.itertext()).strip() for p in elem.findall('.//tei:p', TEI_NS)])

    def _convert_to_html(self, elem) -> str:
        def get_inner_html(node):
            text = node.text or ''
            for child in node:
                ref_id = child.get('ref', '').replace('#', '')
                name = child.text or ""
                if child.tag == f"{{{TEI_NS['tei']}}}persName" and ref_id in self.persons:
                    text += f'<span class="person has-tooltip" data-ref="{ref_id}" data-tooltip="Person: {name}">{name}</span>'
                elif child.tag == f"{{{TEI_NS['tei']}}}placeName" and ref_id in self.places:
                    text += f'<span class="place has-tooltip" data-ref="{ref_id}" data-tooltip="Ort: {name}">{name}</span>'
                elif child.tag == f"{{{TEI_NS['tei']}}}quote": text += f'<q>{name}</q>'
                elif child.tag == f"{{{TEI_NS['tei']}}}bibl": text += f'<cite>{name}</cite>'
                elif child.tag == f"{{{TEI_NS['tei']}}}name" and child.get('type') == 'ship': text += f'<em>{name}</em>'
                if child.tail: text += child.tail
            return text
        return '\n'.join([f'<p>{get_inner_html(p)}</p>' for p in elem.findall('.//tei:p', TEI_NS)])

    def _extract_persons(self, elem, entry_id: str) -> List[str]:
        persons = []
        for pers in elem.findall('.//tei:persName', TEI_NS):
            ref, name = pers.get('ref', '').replace('#', ''), pers.text or ''
            if ref:
                if ref not in self.persons: self.persons[ref] = Person(id=ref, name=name)
                if entry_id not in self.persons[ref].mentions: self.persons[ref].mentions.append(entry_id)
                persons.append(ref)
        return list(set(persons))

    def _extract_places(self, elem, entry_id: str) -> List[str]:
        places = []
        for place in elem.findall('.//tei:placeName', TEI_NS):
            ref, name = place.get('ref', '').replace('#', ''), place.text or ''
            if ref:
                if ref not in self.places: self.places[ref] = Place(id=ref, name=name)
                if entry_id not in self.places[ref].mentions: self.places[ref].mentions.append(entry_id)
                places.append(ref)
        return list(set(places))

    def _extract_themes(self, text: str) -> List[str]:
        themes, text_lower = [], text.lower()
        theme_keywords = {
            'Kolonialverwaltung': ['gouverneur', 'regierung', 'politik', 'kommission'],
            'Militär': ['hauptmann', 'schutztruppe', 'offizier', 'krieg'],
            'Mission': ['missionar', 'gemeinde', 'gottesdienst', 'pastor', 'kirche', 'gebet', 'mission'],
            'Gefangene & Einheimische': ['gefangene', 'lager', 'behandelt', 'witwen', 'waisen', 'eingeborene', 'herero', 'nama'],
            'Gesundheit': ['krank', 'arzt', 'hospital', 'seekrankheit'],
            'Reise': ['reise', 'schiff', 'eisenbahn', 'wagen', 'kabine', 'deck', 'abfahren']
        }
        for theme, keywords in theme_keywords.items():
            if any(keyword in text_lower for keyword in keywords):
                if theme not in themes: themes.append(theme)
                self.themes[theme] += 1
        return themes

    def _slugify(self, text: str) -> str:
        text = text.lower()
        text = re.sub(r'[^a-z0-9\s-]', '', text)
        text = re.sub(r'[\s-]+', '-', text).strip('-')
        return text

    def _export_js_data(self, output_dir: Path):
        # Data for the map
        map_places = []
        for place_id, place in self.places.items():
            if place_id in PLACE_COORDINATES:
                coords = PLACE_COORDINATES[place_id]
                entry_links = "".join([f'<a href="entry_{entry.id}.html">{entry.date_formatted}</a><br>' for entry_id in place.mentions if (entry := self.entries.get(entry_id))])
                map_places.append({
                    "name": place.name, "lat": coords["lat"], "lon": coords["lon"],
                    "popup": f"<strong>{place.name}</strong><br><hr>{entry_links}"
                })
        with open(output_dir / 'map_data.js', 'w', encoding='utf-8') as f:
            f.write(f"const placesData = {json.dumps(map_places, indent=2)};")

        # Data for Timeline.js
        timeline_events = []
        for entry in sorted(self.entries.values(), key=lambda e: e.date):
            try:
                dt = datetime.strptime(entry.date, '%Y-%m-%d')
                preview = (entry.content_raw[:150] + '...') if len(entry.content_raw) > 150 else entry.content_raw
                text_with_link = f"{preview}<br><br><a href='entry_{entry.id}.html'>Zum Eintrag &raquo;</a>"
                
                timeline_events.append({
                    "start_date": {"year": dt.year, "month": dt.month, "day": dt.day},
                    "text": {"headline": f"{entry.weekday}, {entry.date_formatted}", "text": text_with_link}
                })
            except ValueError:
                continue
        
        timeline_json = {"events": timeline_events}
        with open(output_dir / 'timelinejs_data.js', 'w', encoding='utf-8') as f:
            f.write(f"const timeline_json = {json.dumps(timeline_json, indent=2, ensure_ascii=False)};")

    def generate_html_edition(self, output_dir: Path):
        output_dir.mkdir(parents=True, exist_ok=True)
        
        html_template = """<!DOCTYPE html>
<html lang="de"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title}</title><link rel="stylesheet" href="style.css">{head_extra}</head>
<body><header><h1>Tagebuch des Johannes Spiecker</h1><nav>
<a href="index.html">Start</a><a href="background.html">Hintergrund</a><a href="entries.html">Einträge</a><a href="persons.html">Personen</a>
<a href="places.html">Orte</a><a href="themes.html">Themen</a><a href="map.html">Karte</a><a href="timeline.html">Zeitstrahl</a>
</nav></header><main>{content}</main>
<footer><p>Digital Edition - Generated {date}</p></footer>{body_extra}</body></html>"""

        self._generate_index_page(output_dir, html_template)
        self._generate_background_page(output_dir, html_template)
        self._generate_entries_page(output_dir, html_template)
        self._generate_persons_page(output_dir, html_template)
        self._generate_places_page(output_dir, html_template)
        self._generate_themes_page(output_dir, html_template)
        self._generate_entry_detail_pages(output_dir, html_template)
        self._generate_person_detail_pages(output_dir, html_template)
        self._generate_place_detail_pages(output_dir, html_template)
        self._generate_theme_detail_pages(output_dir, html_template)
        self._generate_map_page(output_dir, html_template)
        self._generate_timeline_page(output_dir, html_template)
        
        self._export_js_data(output_dir)
        self._generate_css(output_dir)

    def _generate_index_page(self, output_dir, template):
        # ##################################################################
        # CORRECTED: The image src now points to "Johannes_Spiecker.jpg"
        # ##################################################################
        content = f"""
        <div class="intro-container">
            <img src="Johannes_Spiecker.jpg" alt="Portrait of Johannes Spiecker" class="intro-image">
            <h2>Das Tagebuch des Johannes Spiecker (1905-1907)</h2>
            <p>Diese digitale Edition präsentiert das Tagebuch von Johannes Spiecker, einem Inspektor der Rheinischen Missionsgesellschaft, während seiner Reise durch Deutsch-Südwestafrika von 1905 bis 1907. Spiecker traf unmittelbar nach der brutalsten Phase des Krieges gegen die Herero und Nama ein, einem Ereignis, das heute als der erste Völkermord des 20. Jahrhunderts anerkannt ist.</p>
            <p>Sein Tagebuch ist ein wichtiges historisches Dokument, das einen einzigartigen und oft erschütternden Einblick bietet. Als deutscher Staatsbürger mit Zugang zu Kolonialbeamten und zugleich als geistlicher Leiter der indigenen Opfergemeinden liefert Spiecker einen Augenzeugenbericht über die humanitäre Katastrophe, die Zustände in den Konzentrationslagern und seine eigenen Bemühungen, innerhalb eines brutalen Kolonialsystems für Gerechtigkeit und Barmherzigkeit einzutreten.</p>
        </div>
        <div class="stats"><h3>Statistik der Edition</h3><ul>
        <li>{len(self.entries)} Tagebucheinträge</li><li>{len(self.persons)} erwähnte Personen</li>
        <li>{len(self.places)} erwähnte Orte</li><li>{len(self.themes)} identifizierte Themen</li>
        </ul></div>"""
        with open(output_dir / 'index.html', 'w', encoding='utf-8') as f:
            f.write(template.format(title="Johannes Spiecker Digital Edition", content=content,
                                    date=datetime.now().strftime('%Y-%m-%d'), head_extra="", body_extra=""))

    def _generate_background_page(self, output_dir, template):
        content = """
        <div class="content-box">
            <h2>Historischer Hintergrund zum Tagebuch von Johannes Spiecker</h2>
            
            <h4>Die Rheinische Missionsgesellschaft in Deutsch-Südwestafrika</h4>
            <p>Die Rheinische Missionsgesellschaft (RMG) war bereits seit 1842 in der Region tätig, lange bevor sie 1884 zur deutschen Kolonie „Deutsch-Südwestafrika“ wurde. Über Jahrzehnte bauten die Missionare ein dichtes Netzwerk von Missionsstationen, Schulen und Gemeinden auf und etablierten enge, wenn auch oft paternalistische, Beziehungen zu den Herero- und Nama-Gemeinschaften. Sie spielten eine zentrale Rolle bei der Verschriftlichung indigener Sprachen und fungierten als Vermittler in lokalen Konflikten. Ihre Position war jedoch ambivalent: Einerseits sahen sie sich als Beschützer ihrer Gemeinden, andererseits begrüßten viele Missionare die deutsche Kolonialisierung als stabilisierende Kraft.</p>
            
            <h4>Der Völkermord an den Herero und Nama (1904-1908)</h4>
            <p>Der Aufstand der Herero im Januar 1904 und der spätere Kriegseintritt der Nama markierten den Beginn eines der brutalsten Kolonialverbrechen der Geschichte. Die deutsche Militärführung unter Generalleutnant Lothar von Trotha reagierte mit extremer Gewalt. Nach der Schlacht am Waterberg erließ von Trotha den berüchtigten „Vernichtungsbefehl“, der die systematische Tötung aller Herero innerhalb der deutschen Grenzen anordnete. Tausende wurden in die wasserlose Omaheke-Wüste getrieben, um dort zu verdursten.</p>
            <p>Ab Ende 1904 wurden die Überlebenden in Konzentrationslager interniert, unter anderem auf der Haifischinsel bei Lüderitzbucht. Dort starben Zehntausende an Hunger, Krankheiten wie Skorbut und Ruhr sowie durch brutale Zwangsarbeit. Diese Ereignisse werden heute von der Geschichtswissenschaft und seit 2021 auch offiziell von der deutschen Bundesregierung als Völkermord anerkannt.</p>
            
            <h4>Johannes Spieckers Inspektionsreise (1905-1907)</h4>
            <p>Johannes Spiecker traf im November 1905 in der Kolonie ein, genau zu einem Wendepunkt: General von Trotha war abberufen und durch den zivilen Gouverneur Friedrich von Lindequist ersetzt worden. Die Politik der direkten Vernichtung wich einer Politik der Ausbeutung durch Zwangsarbeit. Spieckers Tagebuch ist eine unschätzbare Quelle für diese Phase.</p>
            <p>Seine Reise hatte einen doppelten Zweck: Zum einen die seelsorgerische Betreuung und der Wiederaufbau der zerstörten Missionsgemeinden, zum anderen die politische Interessenvertretung. Das Tagebuch dokumentiert eindringlich seine Gespräche mit Gouverneur von Lindequist und anderen Beamten, in denen er unermüdlich für eine menschlichere Behandlung der Gefangenen, für Nahrung, Kleidung und medizinische Versorgung plädierte. Er war Augenzeuge der katastrophalen Zustände in den Lagern und beschreibt das Leid mit großer Erschütterung.</p>
            
            <h4>Bedeutung des Tagebuchs</h4>
            <p>Das Tagebuch von Johannes Spiecker ist mehr als nur ein Reisebericht. Es ist das Zeugnis eines Mannes, der im Spannungsfeld zwischen seiner Loyalität zum Deutschen Reich, seiner christlichen Verantwortung und dem schockierenden Anblick der kolonialen Realität stand. Es bietet detaillierte Einblicke in:</p>
            <ul>
                <li>Die unmittelbaren Folgen des Völkermords.</li>
                <li>Die Funktionsweise und Brutalität des deutschen Lagersystems.</li>
                <li>Den schwierigen Versuch der Mission, zwischen den Opfern und den Tätern zu vermitteln.</li>
                <li>Die Denkweise und die Rechtfertigungsstrategien der deutschen Kolonialverwaltung.</li>
            </ul>
            <p>Als historische Quelle ist es von unschätzbarem Wert, um die Komplexität der deutschen Kolonialgeschichte und die Rolle der Missionen darin zu verstehen.</p>
        </div>
        """
        with open(output_dir / 'background.html', 'w', encoding='utf-8') as f:
            f.write(template.format(title="Historischer Hintergrund", content=content,
                                    date=datetime.now().strftime('%Y-%m-%d'), head_extra="", body_extra=""))

    def _generate_entries_page(self, output_dir: Path, template: str):
        entries_content = '<h2>Tagebucheinträge</h2>\n<div class="entries-list">\n'
        sorted_entries = sorted(self.entries.values(), key=lambda x: x.date)
        current_month = None
        for entry in sorted_entries:
            month = entry.date[:7]
            if month != current_month:
                if current_month: entries_content += '</ul>\n'
                entries_content += f'<h3>{self._format_month(month)}</h3>\n<ul>\n'
                current_month = month
            preview = (entry.content_raw[:200] + '...') if len(entry.content_raw) > 200 else entry.content_raw
            entries_content += f'<li><a href="entry_{entry.id}.html"><span class="date">{entry.weekday}, {entry.date_formatted}</span><span class="preview">{preview}</span></a></li>\n'
        if sorted_entries: entries_content += '</ul>\n</div>'
        with open(output_dir / 'entries.html', 'w', encoding='utf-8') as f:
            f.write(template.format(title="Alle Tagebucheinträge", content=entries_content, date=datetime.now().strftime('%Y-%m-%d'), head_extra="", body_extra=""))

    def _format_month(self, month: str) -> str:
        months_de = {'01':'Januar','02':'Februar','03':'März','04':'April','05':'Mai','06':'Juni','07':'Juli','08':'August','09':'September','10':'Oktober','11':'November','12':'Dezember'}
        try:
            year, month_num = month.split('-')
            return f"{months_de.get(month_num, month_num)} {year}"
        except ValueError: return month
            
    def _generate_entry_detail_pages(self, output_dir: Path, template: str):
        sorted_entries = sorted(self.entries.values(), key=lambda x: x.date)
        for i, entry in enumerate(sorted_entries):
            prev_entry = sorted_entries[i-1] if i > 0 else None
            next_entry = sorted_entries[i+1] if i < len(sorted_entries) - 1 else None
            prev_link = f'<a href="entry_{prev_entry.id}.html">&laquo; Vorheriger Eintrag</a>' if prev_entry else '<span></span>'
            next_link = f'<a href="entry_{next_entry.id}.html">Nächster Eintrag &raquo;</a>' if next_entry else '<span></span>'
            nav_html = f'<div class="entry-nav">{prev_link}<div><a href="entries.html">Zurück zur Übersicht</a></div>{next_link}</div>'
            persons_html = "<ul>" + "".join(f'<li><a href="person_{self._slugify(self.persons[p_id].name)}.html">{self.persons[p_id].name}</a></li>' for p_id in sorted(entry.persons)) + "</ul>"
            places_html = "<ul>" + "".join(f'<li><a href="place_{self._slugify(self.places[p_id].name)}.html">{self.places[p_id].name}</a></li>' for p_id in sorted(entry.places)) + "</ul>"
            themes_html = "<ul>" + "".join(f'<li><a href="theme_{self._slugify(theme)}.html">{theme}</a></li>' for theme in sorted(entry.themes)) + "</ul>"
            metadata_html = f"""<div class="entry-metadata"><h3>Metadaten zum Eintrag</h3><details><summary>Erwähnte Personen ({len(entry.persons)})</summary>{persons_html}</details><details><summary>Erwähnte Orte ({len(entry.places)})</summary>{places_html}</details><details><summary>Themen ({len(entry.themes)})</summary>{themes_html}</details></div>"""
            content = f'<div class="diary-entry"><h2>{entry.weekday}, {entry.date_formatted}</h2>{nav_html}<div class="entry-content">{entry.content_html}</div>{metadata_html}</div>'
            with open(output_dir / f"entry_{entry.id}.html", 'w', encoding='utf-8') as f:
                f.write(template.format(title=f"Eintrag vom {entry.date_formatted}", content=content, date=datetime.now().strftime('%Y-%m-%d'), head_extra="", body_extra=""))

    def _generate_persons_page(self, output_dir: Path, template: str):
        content = '<h2>Personenregister</h2><div class="card-index">'
        for person in sorted(self.persons.values(), key=lambda p: p.name.lower()):
            slug = self._slugify(person.name)
            plural = "en" if len(person.mentions) != 1 else ""
            content += f'<a href="person_{slug}.html" class="card-link"><div class="card"><h3>{person.name}</h3><p class="mention-count">{len(person.mentions)} Erwähnung{plural}</p></div></a>'
        content += '</div>'
        with open(output_dir / 'persons.html', 'w', encoding='utf-8') as f:
            f.write(template.format(title="Personenregister", content=content, date=datetime.now().strftime('%Y-%m-%d'), head_extra="", body_extra=""))

    def _generate_places_page(self, output_dir: Path, template: str):
        content = '<h2>Ortsregister</h2><div class="card-index">'
        for place in sorted(self.places.values(), key=lambda p: p.name.lower()):
            slug = self._slugify(place.name)
            plural = "en" if len(place.mentions) != 1 else ""
            content += f'<a href="place_{slug}.html" class="card-link"><div class="card"><h3>{place.name}</h3><p class="mention-count">{len(place.mentions)} Erwähnung{plural}</p></div></a>'
        content += '</div>'
        with open(output_dir / 'places.html', 'w', encoding='utf-8') as f:
            f.write(template.format(title="Ortsregister", content=content, date=datetime.now().strftime('%Y-%m-%d'), head_extra="", body_extra=""))

    def _generate_themes_page(self, output_dir: Path, template: str):
        content = '<h2>Themen</h2><div class="card-index">'
        for theme, count in sorted(self.themes.items(), key=lambda item: item[1], reverse=True):
            slug = self._slugify(theme)
            plural = "en" if count != 1 else ""
            content += f'<a href="theme_{slug}.html" class="card-link"><div class="card"><h3>{theme}</h3><p class="occurrence-count">{count} Vorkomm{plural}</p></div></a>'
        content += '</div>'
        with open(output_dir / 'themes.html', 'w', encoding='utf-8') as f:
            f.write(template.format(title="Themen", content=content, date=datetime.now().strftime('%Y-%m-%d'), head_extra="", body_extra=""))
    
    def _generate_person_detail_pages(self, output_dir: Path, template: str):
        for person in self.persons.values():
            slug = self._slugify(person.name)
            mentions = sorted([(self.entries[eid].date, eid) for eid in person.mentions])
            list_items = "".join([f'<li><a href="entry_{entry.id}.html">{entry.weekday}, {entry.date_formatted}</a></li>' for date, entry_id in mentions if (entry := self.entries.get(entry_id))])
            content = f'<h2>Person: {person.name}</h2><p><a href="persons.html">&laquo; Zurück zum Personenregister</a></p><h3>Erwähnungen im Tagebuch:</h3><ul class="detail-list">{list_items}</ul>'
            with open(output_dir / f'person_{slug}.html', 'w', encoding='utf-8') as f:
                f.write(template.format(title=f"Person: {person.name}", content=content, date=datetime.now().strftime('%Y-%m-%d'), head_extra="", body_extra=""))

    def _generate_place_detail_pages(self, output_dir: Path, template: str):
        for place in self.places.values():
            slug = self._slugify(place.name)
            mentions = sorted([(self.entries[eid].date, eid) for eid in place.mentions])
            list_items = "".join([f'<li><a href="entry_{self.entries[eid].id}.html">{self.entries[eid].weekday}, {self.entries[eid].date_formatted}</a></li>' for date, eid in mentions])
            content = f'<h2>Ort: {place.name}</h2><p><a href="places.html">&laquo; Zurück zum Ortsregister</a></p><h3>Erwähnungen im Tagebuch:</h3><ul class="detail-list">{list_items}</ul>'
            with open(output_dir / f'place_{slug}.html', 'w', encoding='utf-8') as f:
                f.write(template.format(title=f"Ort: {place.name}", content=content, date=datetime.now().strftime('%Y-%m-%d'), head_extra="", body_extra=""))

    def _generate_theme_detail_pages(self, output_dir: Path, template: str):
        theme_mentions = defaultdict(list)
        for entry in self.entries.values():
            for theme in entry.themes: theme_mentions[theme].append(entry.id)
        for theme, entry_ids in theme_mentions.items():
            slug = self._slugify(theme)
            mentions = sorted([(self.entries[eid].date, eid) for eid in entry_ids])
            list_items = "".join([f'<li><a href="entry_{self.entries[eid].id}.html">{self.entries[eid].weekday}, {self.entries[eid].date_formatted}</a></li>' for date, eid in mentions])
            content = f'<h2>Thema: {theme}</h2><p><a href="themes.html">&laquo; Zurück zur Themenübersicht</a></p><h3>Einträge zu diesem Thema:</h3><ul class="detail-list">{list_items}</ul>'
            with open(output_dir / f'theme_{slug}.html', 'w', encoding='utf-8') as f:
                f.write(template.format(title=f"Thema: {theme}", content=content, date=datetime.now().strftime('%Y-%m-%d'), head_extra="", body_extra=""))

    def _generate_map_page(self, output_dir: Path, template: str):
        head_extra = """
        <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css" integrity="sha256-p4NxAoJBhIIN+hmNHrzRCf9tD/miZyoHS5obTRR9BMY=" crossorigin=""/>
        """
        body_extra = """
        <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js" integrity="sha256-20nQCchB9co0qIjJZRGuk2/Z9VM+kNiyxNV1lvTlZBo=" crossorigin=""></script>
        <script src="map_data.js"></script>
        <script src="custom_map.js"></script>
        """
        content = '<h2>Interaktive Karte der Reise</h2><div id="map"></div>'
        with open(output_dir / 'map.html', 'w', encoding='utf-8') as f:
            f.write(template.format(title="Interaktive Karte", content=content,
                                    date=datetime.now().strftime('%Y-%m-%d'),
                                    head_extra=head_extra, body_extra=body_extra))

    def _generate_timeline_page(self, output_dir: Path, template: str):
        head_extra = """
        <link rel="stylesheet" href="https://cdn.knightlab.com/libs/timeline3/latest/css/timeline.css" title="timeline-styles">
        """
        body_extra = """
        <script src="https://cdn.knightlab.com/libs/timeline3/latest/js/timeline.js"></script>
        <script src="timelinejs_data.js"></script>
        <script>
            window.addEventListener('load', function() {
                timeline = new TL.Timeline('timeline-embed', timeline_json, {
                    language: 'de',
                    hash_bookmark: true
                });
            });
        </script>
        """
        content = '<h2>Visueller Zeitstrahl der Einträge</h2><div id="timeline-embed" style="height: 600px"></div>'
        with open(output_dir / 'timeline.html', 'w', encoding='utf-8') as f:
            f.write(template.format(title="Zeitstrahl", content=content,
                                    date=datetime.now().strftime('%Y-%m-%d'),
                                    head_extra=head_extra, body_extra=body_extra))

    def _generate_css(self, output_dir: Path):
        full_css = """
        :root { --primary-color: #2c3e50; --secondary-color: #34495e; --accent-color: #3498db; --text-color: #333; --bg-color: #f5f5f5; --card-bg: white; }
        * { box-sizing: border-box; }
        body { font-family: 'Georgia', serif; line-height: 1.6; color: var(--text-color); background: var(--bg-color); margin: 0; padding: 0; }
        header { background: var(--primary-color); color: white; padding: 1rem; box-shadow: 0 2px 5px rgba(0,0,0,0.1); }
        header h1 { margin: 0 0 1rem 0; text-align: center; }
        nav { text-align: center; }
        nav a { color: white; text-decoration: none; margin: 0 0.5rem; padding: 0.5rem; border-radius: 3px; transition: background 0.3s; }
        nav a:hover { background: rgba(255,255,255,0.1); }
        main { max-width: 900px; margin: 2rem auto; padding: 0 1rem; }
        .content-box, .diary-entry { background: var(--card-bg); padding: 1rem 2rem 2rem 2rem; border-radius: 8px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
        .intro-container { background: var(--card-bg); padding: 2rem; border-radius: 8px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); overflow: hidden; }
        .intro-image { float: right; margin: 0 0 1rem 1.5rem; width: 200px; border-radius: 4px; box-shadow: 0 2px 8px rgba(0,0,0,0.2); }
        .entry-nav { margin: 1rem 0; padding: 1rem 0; border-top: 1px solid #ddd; border-bottom: 1px solid #ddd; display: flex; justify-content: space-between; align-items: center; }
        .entry-content { margin: 2rem 0; font-size: 1.1rem; line-height: 1.8; }
        .entry-content p { margin: 1em 0; }
        .entry-metadata { background: #f9f9f9; padding: 1rem; border-radius: 5px; margin-top: 2rem; }
        .entry-metadata h3 { margin-top: 0; color: var(--secondary-color); }
        .entry-metadata ul { list-style: none; padding: 0; }
        .entry-metadata li { margin: 0.5rem 0; }
        .person { color: var(--accent-color); font-weight: bold; }
        .place { color: #27ae60; font-weight: bold; }
        .card-index { display: grid; grid-template-columns: repeat(auto-fill, minmax(250px, 1fr)); gap: 1rem; margin-top: 2rem; }
        .card-link { text-decoration: none; color: inherit; }
        .card { background: var(--card-bg); padding: 1.5rem; border-radius: 8px; box-shadow: 0 2px 5px rgba(0,0,0,0.1); transition: transform 0.2s, box-shadow 0.2s; height: 100%; }
        .card:hover { transform: translateY(-2px); box-shadow: 0 4px 12px rgba(0,0,0,0.15); }
        .card h3 { margin-top: 0; }
        .mention-count, .occurrence-count { color: #666; font-size: 0.9rem; }
        .entries-list ul, .detail-list { list-style: none; padding: 0; }
        .entries-list li, .detail-list li { margin: 1rem 0; padding: 1rem; background: var(--card-bg); border-radius: 5px; box-shadow: 0 2px 5px rgba(0,0,0,0.1); transition: transform 0.2s; }
        .entries-list li:hover, .detail-list li:hover { transform: translateX(5px); }
        .entries-list a, .detail-list a { text-decoration: none; color: inherit; display: block; }
        .date { font-weight: bold; display: block; color: var(--secondary-color); margin-bottom: 0.5rem; }
        .preview { display: block; color: #666; line-height: 1.4; }
        details { margin: 1rem 0; }
        summary { cursor: pointer; padding: 0.5rem; background: #f0f0f0; border-radius: 3px; transition: background 0.2s; font-weight: bold; }
        summary:hover { background: #e0e0e0; }
        .stats { background: var(--card-bg); padding: 1.5rem; border-radius: 8px; margin: 2rem 0; }
        .stats ul { list-style: none; padding: 0; display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 1rem; }
        .stats li { padding: 1rem; background: #f9f9f9; border-radius: 5px; text-align: center; font-size: 1.1rem; }
        footer { background: var(--secondary-color); color: white; text-align: center; padding: 1rem; margin-top: 4rem; }
        .has-tooltip { position: relative; cursor: help; border-bottom: 1px dotted #999; }
        .has-tooltip::after { content: attr(data-tooltip); position: absolute; bottom: 125%; left: 50%; transform: translateX(-50%); min-width: 150px; padding: 8px 12px; border-radius: 5px; background: var(--secondary-color); color: white; font-size: 0.9rem; text-align: center; visibility: hidden; opacity: 0; transition: opacity 0.2s ease-in-out; z-index: 10; }
        .has-tooltip:hover::after { visibility: visible; opacity: 1; }
        #map { height: 600px; border-radius: 8px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
        .leaflet-popup-content-wrapper { border-radius: 5px; }
        .leaflet-popup-content hr { margin: 5px 0; }
        .leaflet-popup-content a { display: block; margin: 2px 0; font-size: 0.9rem; }
        #timeline-embed { border: 1px solid #ddd; border-radius: 8px; }
        @media (max-width: 768px) { .card-index { grid-template-columns: 1fr; } nav a { display: block; margin: 0.5rem 0; } .intro-image { float: none; display: block; margin: 0 auto 1.5rem auto; } }
        """
        with open(output_dir / 'style.css', 'w', encoding='utf-8') as f:
            f.write(full_css)

    def run(self, output_dir: str = 'edition_output'):
        output_path = Path(output_dir)
        print("Loading XML...")
        self.load_xml()
        print("Processing entries...")
        self.process_entries()
        print(f"Processed {len(self.entries)} entries, {len(self.persons)} persons, {len(self.places)} places.")
        print("Generating HTML edition...")
        self.generate_html_edition(output_path)
        print(f"Edition generated in {output_path}")

def main():
    xml_file = 'diary.xml'
    output_dir = 'edition_output'
    if not Path(xml_file).exists():
        print(f"Error: '{xml_file}' not found.")
        return
    processor = SpieckerEditionProcessor(xml_file)
    processor.run(output_dir)

if __name__ == '__main__':
    main()