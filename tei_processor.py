#!/usr/bin/env python3
"""
Digital Edition Generator for Johannes Spiecker's Diary
Processes TEI-XML to create multi-format digital edition
"""

import xml.etree.ElementTree as ET
import json
import re
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass, field, asdict
from collections import defaultdict

# Register TEI namespace
TEI_NS = {'tei': 'http://www.tei-c.org/ns/1.0'}

@dataclass
class Person:
    """Represents a person mentioned in the diary"""
    id: str
    name: str
    role: Optional[str] = None
    description: Optional[str] = None
    mentions: List[str] = field(default_factory=list)
    relationships: List[Tuple[str, str]] = field(default_factory=list)

@dataclass
class Place:
    """Represents a place mentioned in the diary"""
    id: str
    name: str
    type: Optional[str] = None
    region: Optional[str] = None
    coordinates: Optional[Tuple[float, float]] = None
    mentions: List[str] = field(default_factory=list)

@dataclass
class DiaryEntry:
    """Represents a single diary entry"""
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
    """Main processor for creating digital edition"""
    
    def __init__(self, xml_path: str, context_path: Optional[str] = None):
        self.xml_path = Path(xml_path)
        self.context_path = Path(context_path) if context_path else None
        self.tree = None
        self.root = None
        self.entries: Dict[str, DiaryEntry] = {}
        self.persons: Dict[str, Person] = {}
        self.places: Dict[str, Place] = {}
        self.themes: Dict[str, int] = defaultdict(int)
        
    def load_xml(self):
        """Load and parse TEI-XML file"""
        self.tree = ET.parse(self.xml_path)
        self.root = self.tree.getroot()
        
    def extract_metadata(self) -> Dict:
        """Extract document metadata from TEI header"""
        header = self.root.find('.//tei:teiHeader', TEI_NS)
        metadata = {
            'title': header.findtext('.//tei:title', '', TEI_NS),
            'author': header.findtext('.//tei:author', '', TEI_NS),
            'editor': header.findtext('.//tei:editor', '', TEI_NS),
            'publication': header.findtext('.//tei:publicationStmt/tei:p', '', TEI_NS),
            'source': header.findtext('.//tei:sourceDesc/tei:p', '', TEI_NS)
        }
        return metadata
    
    def process_entries(self):
        """Process all diary entries"""
        entries = self.root.findall('.//tei:div[@type="entry"]', TEI_NS)
        
        for entry_elem in entries:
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
                
                # HTML content must be generated after persons/places are processed
                content_html = self._convert_to_html(entry_elem)
                
                entry = DiaryEntry(
                    id=entry_id, date=date_raw, date_formatted=date_formatted,
                    weekday=weekday, content_raw=content_raw, content_html=content_html,
                    persons=persons, places=places, themes=themes
                )
                self.entries[entry_id] = entry
    
    def _extract_weekday(self, date_text: str) -> str:
        """Extract weekday from date text"""
        weekdays = ['Montag', 'Dienstag', 'Mittwoch', 'Donnerstag', 'Freitag', 'Samstag', 'Sonntag']
        for day in weekdays:
            if day in date_text:
                return day
        return ''
    
    def _format_date(self, date_raw: str) -> str:
        """Format date for display"""
        try:
            dt = datetime.strptime(date_raw, '%Y-%m-%d')
            return dt.strftime('%d. %B %Y')
        except ValueError:
            return date_raw
    
    def _extract_text(self, elem) -> str:
        """Extract plain text from element"""
        text_parts = []
        for p in elem.findall('.//tei:p', TEI_NS):
            text = ''.join(p.itertext())
            text_parts.append(text.strip())
        return '\n\n'.join(text_parts)

    # ##################################################################
    # MODIFIED: Function updated to add tooltip attributes to HTML
    # ##################################################################
    def _convert_to_html(self, elem) -> str:
        """Convert TEI paragraphs to an HTML string with tooltips."""

        def get_inner_html(node):
            text = node.text or ''
            for child in node:
                ref_id = child.get('ref', '').replace('#', '')
                
                if child.tag == f"{{{TEI_NS['tei']}}}persName" and ref_id in self.persons:
                    person = self.persons[ref_id]
                    text += f'<span class="person has-tooltip" data-ref="{ref_id}" data-tooltip="Person: {person.name}">{child.text or ""}</span>'
                elif child.tag == f"{{{TEI_NS['tei']}}}placeName" and ref_id in self.places:
                    place = self.places[ref_id]
                    text += f'<span class="place has-tooltip" data-ref="{ref_id}" data-tooltip="Ort: {place.name}">{child.text or ""}</span>'
                elif child.tag == f"{{{TEI_NS['tei']}}}quote":
                    text += f'<q>{child.text or ""}</q>'
                elif child.tag == f"{{{TEI_NS['tei']}}}bibl":
                    text += f'<cite>{child.text or ""}</cite>'
                elif child.tag == f"{{{TEI_NS['tei']}}}name" and child.get('type') == 'ship':
                    text += f'<em>{child.text or ""}</em>'
                
                if child.tail:
                    text += child.tail
            return text

        html_parts = [f'<p>{get_inner_html(p)}</p>' for p in elem.findall('.//tei:p', TEI_NS)]
        return '\n'.join(html_parts)

    def _extract_persons(self, elem, entry_id: str) -> List[str]:
        """Extract person references from entry"""
        persons = []
        for pers in elem.findall('.//tei:persName', TEI_NS):
            ref = pers.get('ref', '').replace('#', '')
            name = pers.text or ''
            if ref:
                if ref not in self.persons:
                    self.persons[ref] = Person(id=ref, name=name)
                if entry_id not in self.persons[ref].mentions:
                    self.persons[ref].mentions.append(entry_id)
                persons.append(ref)
        return list(set(persons))
    
    def _extract_places(self, elem, entry_id: str) -> List[str]:
        """Extract place references from entry"""
        places = []
        for place in elem.findall('.//tei:placeName', TEI_NS):
            ref = place.get('ref', '').replace('#', '')
            name = place.text or ''
            if ref:
                if ref not in self.places:
                    self.places[ref] = Place(id=ref, name=name)
                if entry_id not in self.places[ref].mentions:
                    self.places[ref].mentions.append(entry_id)
                places.append(ref)
        return list(set(places))
    
    def _extract_themes(self, text: str) -> List[str]:
        """Extract themes based on keyword analysis"""
        themes = []
        theme_keywords = {
            'Kolonialverwaltung': ['Gouverneur', 'Regierung', 'Politik', 'Kommission'],
            'Militär': ['Hauptmann', 'Schutztruppe', 'Offizier', 'Krieg'],
            'Mission': ['Missionar', 'Gemeinde', 'Gottesdienst', 'Pastor', 'Kirche', 'Gebet', 'Mission'],
            'Gefangene & Einheimische': ['Gefangene', 'Lager', 'behandelt', 'Witwen', 'Waisen', 'Eingeborene', 'Herero', 'Nama'],
            'Gesundheit': ['krank', 'Arzt', 'Hospital', 'Seekrankheit'],
            'Reise': ['Reise', 'Schiff', 'Eisenbahn', 'Wagen', 'Kabine', 'Deck', 'abfahren']
        }
        text_lower = text.lower()
        for theme, keywords in theme_keywords.items():
            if any(keyword.lower() in text_lower for keyword in keywords):
                if theme not in themes:
                    themes.append(theme)
                self.themes[theme] += 1
        return themes
    
    # ##################################################################
    # NEW: Helper function to create URL-friendly slugs from strings
    # ##################################################################
    def _slugify(self, text: str) -> str:
        """Convert a string to a URL-friendly slug."""
        text = text.lower()
        text = re.sub(r'[^a-z0-9\s-]', '', text)
        text = re.sub(r'[\s-]+', '-', text).strip('-')
        return text

    def generate_html_edition(self, output_dir: Path):
        """Generate HTML files for web edition"""
        output_dir.mkdir(parents=True, exist_ok=True)
        
        html_template = """<!DOCTYPE html>
<html lang="de">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    <link rel="stylesheet" href="style.css">
</head>
<body>
    <header>
        <h1>Tagebuch des Johannes Spiecker</h1>
        <nav>
            <a href="index.html">Start</a>
            <a href="entries.html">Einträge</a>
            <a href="persons.html">Personen</a>
            <a href="places.html">Orte</a>
            <a href="themes.html">Themen</a>
        </nav>
    </header>
    <main>
        {content}
    </main>
    <footer>
        <p>Digital Edition - Generated {date}</p>
    </footer>
</body>
</html>"""
        
        index_content = f"""
        <h2>Über diese Edition</h2>
        <p>Digitale Edition des Tagebuchs von Johannes Spiecker, Missionsinspektor der Rheinischen Mission, aus dem Jahr 1905.</p>
        <div class="stats">
            <h3>Statistik</h3>
            <ul>
                <li>{len(self.entries)} Tagebucheinträge</li>
                <li>{len(self.persons)} erwähnte Personen</li>
                <li>{len(self.places)} erwähnte Orte</li>
                <li>{len(self.themes)} identifizierte Themen</li>
            </ul>
        </div>"""
        
        with open(output_dir / 'index.html', 'w', encoding='utf-8') as f:
            f.write(html_template.format(
                title="Johannes Spiecker - Tagebuch Digital Edition",
                content=index_content, date=datetime.now().strftime('%Y-%m-%d')
            ))
        
        # Generate all pages
        self._generate_entries_page(output_dir, html_template)
        self._generate_persons_page(output_dir, html_template)
        self._generate_places_page(output_dir, html_template)
        self._generate_themes_page(output_dir, html_template)
        self._generate_entry_detail_pages(output_dir, html_template)
        
        # Generate new detail pages
        self._generate_person_detail_pages(output_dir, html_template)
        self._generate_place_detail_pages(output_dir, html_template)
        self._generate_theme_detail_pages(output_dir, html_template)
        
        self._generate_css(output_dir)
        
    def _generate_entries_page(self, output_dir: Path, template: str):
        """Generate entries overview page"""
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
            f.write(template.format(title="Alle Tagebucheinträge", content=entries_content, date=datetime.now().strftime('%Y-%m-%d')))
    
    def _format_month(self, month: str) -> str:
        """Format month string for display"""
        months_de = {'01':'Januar','02':'Februar','03':'März','04':'April','05':'Mai','06':'Juni','07':'Juli','08':'August','09':'September','10':'Oktober','11':'November','12':'Dezember'}
        try:
            year, month_num = month.split('-')
            return f"{months_de.get(month_num, month_num)} {year}"
        except ValueError: return month

    def _generate_entry_detail_pages(self, output_dir: Path, template: str):
        """Generate individual pages for each entry"""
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
                f.write(template.format(title=f"Eintrag vom {entry.date_formatted}", content=content, date=datetime.now().strftime('%Y-%m-%d')))

    # ##################################################################
    # MODIFIED: Index pages now link to new detail pages
    # ##################################################################
    def _generate_persons_page(self, output_dir: Path, template: str):
        content = '<h2>Personenregister</h2><div class="card-index">'
        for person in sorted(self.persons.values(), key=lambda p: p.name.lower()):
            slug = self._slugify(person.name)
            plural = "en" if len(person.mentions) != 1 else ""
            content += f'<a href="person_{slug}.html" class="card-link"><div class="card"><h3>{person.name}</h3><p class="mention-count">{len(person.mentions)} Erwähnung{plural}</p></div></a>'
        content += '</div>'
        with open(output_dir / 'persons.html', 'w', encoding='utf-8') as f:
            f.write(template.format(title="Personenregister", content=content, date=datetime.now().strftime('%Y-%m-%d')))

    def _generate_places_page(self, output_dir: Path, template: str):
        content = '<h2>Ortsregister</h2><div class="card-index">'
        for place in sorted(self.places.values(), key=lambda p: p.name.lower()):
            slug = self._slugify(place.name)
            plural = "en" if len(place.mentions) != 1 else ""
            content += f'<a href="place_{slug}.html" class="card-link"><div class="card"><h3>{place.name}</h3><p class="mention-count">{len(place.mentions)} Erwähnung{plural}</p></div></a>'
        content += '</div>'
        with open(output_dir / 'places.html', 'w', encoding='utf-8') as f:
            f.write(template.format(title="Ortsregister", content=content, date=datetime.now().strftime('%Y-%m-%d')))

    def _generate_themes_page(self, output_dir: Path, template: str):
        content = '<h2>Themen</h2><div class="card-index">'
        for theme, count in sorted(self.themes.items(), key=lambda item: item[1], reverse=True):
            slug = self._slugify(theme)
            plural = "en" if count != 1 else ""
            content += f'<a href="theme_{slug}.html" class="card-link"><div class="card"><h3>{theme}</h3><p class="occurrence-count">{count} Vorkomm{plural}</p></div></a>'
        content += '</div>'
        with open(output_dir / 'themes.html', 'w', encoding='utf-8') as f:
            f.write(template.format(title="Themen", content=content, date=datetime.now().strftime('%Y-%m-%d')))

    # ##################################################################
    # NEW: Functions to generate detail pages for each entity
    # ##################################################################
    def _generate_person_detail_pages(self, output_dir: Path, template: str):
        for person in self.persons.values():
            slug = self._slugify(person.name)
            mentions = sorted([(self.entries[eid].date, eid) for eid in person.mentions])
            
            list_items = ""
            for date, entry_id in mentions:
                entry = self.entries[entry_id]
                list_items += f'<li><a href="entry_{entry.id}.html">{entry.weekday}, {entry.date_formatted}</a></li>'
            
            content = f'<h2>Person: {person.name}</h2><p><a href="persons.html">&laquo; Zurück zum Personenregister</a></p><h3>Erwähnungen im Tagebuch:</h3><ul class="detail-list">{list_items}</ul>'
            with open(output_dir / f'person_{slug}.html', 'w', encoding='utf-8') as f:
                f.write(template.format(title=f"Person: {person.name}", content=content, date=datetime.now().strftime('%Y-%m-%d')))

    def _generate_place_detail_pages(self, output_dir: Path, template: str):
        for place in self.places.values():
            slug = self._slugify(place.name)
            mentions = sorted([(self.entries[eid].date, eid) for eid in place.mentions])

            list_items = "".join([f'<li><a href="entry_{self.entries[eid].id}.html">{self.entries[eid].weekday}, {self.entries[eid].date_formatted}</a></li>' for date, eid in mentions])
            
            content = f'<h2>Ort: {place.name}</h2><p><a href="places.html">&laquo; Zurück zum Ortsregister</a></p><h3>Erwähnungen im Tagebuch:</h3><ul class="detail-list">{list_items}</ul>'
            with open(output_dir / f'place_{slug}.html', 'w', encoding='utf-8') as f:
                f.write(template.format(title=f"Ort: {place.name}", content=content, date=datetime.now().strftime('%Y-%m-%d')))

    def _generate_theme_detail_pages(self, output_dir: Path, template: str):
        theme_mentions = defaultdict(list)
        for entry in self.entries.values():
            for theme in entry.themes:
                theme_mentions[theme].append(entry.id)

        for theme, entry_ids in theme_mentions.items():
            slug = self._slugify(theme)
            mentions = sorted([(self.entries[eid].date, eid) for eid in entry_ids])

            list_items = "".join([f'<li><a href="entry_{self.entries[eid].id}.html">{self.entries[eid].weekday}, {self.entries[eid].date_formatted}</a></li>' for date, eid in mentions])

            content = f'<h2>Thema: {theme}</h2><p><a href="themes.html">&laquo; Zurück zur Themenübersicht</a></p><h3>Einträge zu diesem Thema:</h3><ul class="detail-list">{list_items}</ul>'
            with open(output_dir / f'theme_{slug}.html', 'w', encoding='utf-8') as f:
                f.write(template.format(title=f"Thema: {theme}", content=content, date=datetime.now().strftime('%Y-%m-%d')))

    # ##################################################################
    # MODIFIED: CSS now includes styles for tooltips
    # ##################################################################
    def _generate_css(self, output_dir: Path):
        css = """
        :root {
            --primary-color: #2c3e50; --secondary-color: #34495e; --accent-color: #3498db;
            --text-color: #333; --bg-color: #f5f5f5; --card-bg: white;
        }
        * { box-sizing: border-box; }
        body { font-family: 'Georgia', serif; line-height: 1.6; color: var(--text-color); background: var(--bg-color); margin: 0; padding: 0; }
        header { background: var(--primary-color); color: white; padding: 1rem; box-shadow: 0 2px 5px rgba(0,0,0,0.1); }
        header h1 { margin: 0 0 1rem 0; text-align: center; }
        nav { text-align: center; }
        nav a { color: white; text-decoration: none; margin: 0 1rem; padding: 0.5rem; border-radius: 3px; transition: background 0.3s; }
        nav a:hover { background: rgba(255,255,255,0.1); }
        main { max-width: 900px; margin: 2rem auto; padding: 0 1rem; }
        .diary-entry { background: var(--card-bg); padding: 2rem; border-radius: 8px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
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
        
        /* --- Tooltip Styles --- */
        .has-tooltip { position: relative; cursor: help; border-bottom: 1px dotted #999; }
        .has-tooltip::after {
            content: attr(data-tooltip);
            position: absolute;
            bottom: 125%;
            left: 50%;
            transform: translateX(-50%);
            min-width: 150px;
            padding: 8px 12px;
            border-radius: 5px;
            background: var(--secondary-color);
            color: white;
            font-size: 0.9rem;
            text-align: center;
            visibility: hidden;
            opacity: 0;
            transition: opacity 0.2s ease-in-out;
            z-index: 10;
        }
        .has-tooltip:hover::after { visibility: visible; opacity: 1; }

        @media (max-width: 768px) {
            .card-index { grid-template-columns: 1fr; }
            nav a { display: block; margin: 0.5rem 0; }
        }
        """
        with open(output_dir / 'style.css', 'w', encoding='utf-8') as f:
            f.write(css)
    
    def run(self, output_dir: str = 'edition_output'):
        """Main execution method"""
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
    """Main entry point for the script."""
    xml_file = 'diary.xml'
    output_dir = 'edition_output'
    if not Path(xml_file).exists():
        print(f"Error: The file '{xml_file}' was not found in the current directory.")
        return
    processor = SpieckerEditionProcessor(xml_file)
    processor.run(output_dir)

if __name__ == '__main__':
    main()