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
                
                # Parse date components
                weekday = self._extract_weekday(date_text)
                date_formatted = self._format_date(date_raw)
                
                # Extract content
                content_raw = self._extract_text(entry_elem)
                content_html = self._convert_to_html(entry_elem)
                
                # Extract entities
                persons = self._extract_persons(entry_elem, entry_id)
                places = self._extract_places(entry_elem, entry_id)
                themes = self._extract_themes(content_raw)
                
                # Create entry object
                entry = DiaryEntry(
                    id=entry_id,
                    date=date_raw,
                    date_formatted=date_formatted,
                    weekday=weekday,
                    content_raw=content_raw,
                    content_html=content_html,
                    persons=persons,
                    places=places,
                    themes=themes
                )
                
                self.entries[entry_id] = entry
    
    def _extract_weekday(self, date_text: str) -> str:
        """Extract weekday from date text"""
        weekdays = ['Montag', 'Dienstag', 'Mittwoch', 'Donnerstag', 
                   'Freitag', 'Samstag', 'Sonntag']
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

    def _convert_to_html(self, elem) -> str:
        """Convert TEI paragraphs to an HTML string."""

        def get_inner_html(node):
            """Recursively process nodes to build HTML content."""
            # Start with the node's own text
            text = node.text or ''
            
            # Process all child elements
            for child in node:
                if child.tag == f"{{{TEI_NS['tei']}}}persName":
                    ref = child.get('ref', '').replace('#', '')
                    name = child.text or ''
                    text += f'<span class="person" data-ref="{ref}">{name}</span>'
                elif child.tag == f"{{{TEI_NS['tei']}}}placeName":
                    ref = child.get('ref', '').replace('#', '')
                    name = child.text or ''
                    text += f'<span class="place" data-ref="{ref}">{name}</span>'
                elif child.tag == f"{{{TEI_NS['tei']}}}quote":
                    quote = child.text or ''
                    text += f'<q>{quote}</q>'
                elif child.tag == f"{{{TEI_NS['tei']}}}bibl":
                    bibl = child.text or ''
                    text += f'<cite>{bibl}</cite>'
                elif child.tag == f"{{{TEI_NS['tei']}}}name" and child.get('type') == 'ship':
                    ship_name = child.text or ''
                    text += f'<em>{ship_name}</em>'
                
                # Append the text that follows the child element (the "tail")
                if child.tail:
                    text += child.tail
            return text

        html_parts = []
        for p in elem.findall('.//tei:p', TEI_NS):
            inner_html = get_inner_html(p)
            html_parts.append(f'<p>{inner_html}</p>')
            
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
                themes.append(theme)
                self.themes[theme] += 1
        
        return list(set(themes))
    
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
        
        # Generate index page
        index_content = f"""
        <h2>Über diese Edition</h2>
        <p>Digitale Edition des Tagebuchs von Johannes Spiecker, 
        Missionsinspektor der Rheinischen Mission, aus dem Jahr 1905.</p>
        <div class="stats">
            <h3>Statistik</h3>
            <ul>
                <li>{len(self.entries)} Tagebucheinträge</li>
                <li>{len(self.persons)} erwähnte Personen</li>
                <li>{len(self.places)} erwähnte Orte</li>
                <li>{len(self.themes)} identifizierte Themen</li>
            </ul>
        </div>
        """
        
        with open(output_dir / 'index.html', 'w', encoding='utf-8') as f:
            f.write(html_template.format(
                title="Johannes Spiecker - Tagebuch Digital Edition",
                content=index_content,
                date=datetime.now().strftime('%Y-%m-%d')
            ))
        
        # Generate subpages
        self._generate_entries_page(output_dir, html_template)
        self._generate_persons_page(output_dir, html_template)
        self._generate_places_page(output_dir, html_template)
        self._generate_themes_page(output_dir, html_template)
        self._generate_entry_detail_pages(output_dir, html_template)
        
        self._generate_css(output_dir)
        
    def _generate_entries_page(self, output_dir: Path, template: str):
        """Generate entries overview page"""
        entries_content = '<h2>Tagebucheinträge</h2>\n<div class="entries-list">\n'
        
        sorted_entries = sorted(self.entries.values(), key=lambda x: x.date)
        
        current_month = None
        for entry in sorted_entries:
            month = entry.date[:7]
            if month != current_month:
                if current_month:
                    entries_content += '</ul>\n'
                entries_content += f'<h3>{self._format_month(month)}</h3>\n<ul>\n'
                current_month = month
            
            preview = (entry.content_raw[:200] + '...') if len(entry.content_raw) > 200 else entry.content_raw
            entries_content += f'''
            <li>
                <a href="entry_{entry.id}.html">
                    <span class="date">{entry.weekday}, {entry.date_formatted}</span>
                    <span class="preview">{preview}</span>
                </a>
            </li>\n'''
        
        if sorted_entries:
            entries_content += '</ul>\n</div>'
        
        with open(output_dir / 'entries.html', 'w', encoding='utf-8') as f:
            f.write(template.format(
                title="Alle Tagebucheinträge",
                content=entries_content,
                date=datetime.now().strftime('%Y-%m-%d')
            ))
    
    def _format_month(self, month: str) -> str:
        """Format month string for display"""
        months_de = {
            '01': 'Januar', '02': 'Februar', '03': 'März',
            '04': 'April', '05': 'Mai', '06': 'Juni',
            '07': 'Juli', '08': 'August', '09': 'September',
            '10': 'Oktober', '11': 'November', '12': 'Dezember'
        }
        try:
            year, month_num = month.split('-')
            return f"{months_de.get(month_num, month_num)} {year}"
        except ValueError:
            return month

    def _generate_entry_detail_pages(self, output_dir: Path, template: str):
        """Generate individual pages for each entry"""
        sorted_entries = sorted(self.entries.values(), key=lambda x: x.date)
        
        for i, entry in enumerate(sorted_entries):
            prev_entry = sorted_entries[i-1] if i > 0 else None
            next_entry = sorted_entries[i+1] if i < len(sorted_entries) - 1 else None

            prev_link = f'<a href="entry_{prev_entry.id}.html">&laquo; Vorheriger Eintrag</a>' if prev_entry else '<span></span>'
            next_link = f'<a href="entry_{next_entry.id}.html">Nächster Eintrag &raquo;</a>' if next_entry else '<span></span>'
            
            nav_html = f'<div class="entry-nav">{prev_link}<div><a href="entries.html">Zurück zur Übersicht</a></div>{next_link}</div>'

            persons_html = "<ul>" + "".join(f'<li>{self.persons[p_id].name}</li>' for p_id in sorted(entry.persons)) + "</ul>"
            places_html = "<ul>" + "".join(f'<li>{self.places[p_id].name}</li>' for p_id in sorted(entry.places)) + "</ul>"
            themes_html = "<ul>" + "".join(f'<li>{theme}</li>' for theme in sorted(entry.themes)) + "</ul>"

            metadata_html = f"""
            <div class="entry-metadata">
                <h3>Metadaten zum Eintrag</h3>
                <details>
                    <summary>Erwähnte Personen ({len(entry.persons)})</summary>
                    {persons_html}
                </details>
                <details>
                    <summary>Erwähnte Orte ({len(entry.places)})</summary>
                    {places_html}
                </details>
                 <details>
                    <summary>Themen ({len(entry.themes)})</summary>
                    {themes_html}
                </details>
            </div>
            """
            
            content = f"""
            <div class="diary-entry">
                <h2>{entry.weekday}, {entry.date_formatted}</h2>
                {nav_html}
                <div class="entry-content">
                    {entry.content_html}
                </div>
                {metadata_html}
            </div>
            """
            
            with open(output_dir / f"entry_{entry.id}.html", 'w', encoding='utf-8') as f:
                f.write(template.format(
                    title=f"Eintrag vom {entry.date_formatted}",
                    content=content,
                    date=datetime.now().strftime('%Y-%m-%d')
                ))

    def _generate_persons_page(self, output_dir: Path, template: str):
        """Generate persons index page"""
        content = '<h2>Personenregister</h2><div class="card-index">'
        sorted_persons = sorted(self.persons.values(), key=lambda p: p.name.lower())

        for person in sorted_persons:
            mention_count = len(person.mentions)
            plural = "en" if mention_count != 1 else ""
            content += f"""
            <div class="card">
                <h3>{person.name}</h3>
                <p class="mention-count">{mention_count} Erwähnung{plural}</p>
            </div>
            """
        content += '</div>'
        
        with open(output_dir / 'persons.html', 'w', encoding='utf-8') as f:
            f.write(template.format(
                title="Personenregister",
                content=content,
                date=datetime.now().strftime('%Y-%m-%d')
            ))

    def _generate_places_page(self, output_dir: Path, template: str):
        """Generate places index page"""
        content = '<h2>Ortsregister</h2><div class="card-index">'
        sorted_places = sorted(self.places.values(), key=lambda p: p.name.lower())

        for place in sorted_places:
            mention_count = len(place.mentions)
            plural = "en" if mention_count != 1 else ""
            content += f"""
            <div class="card">
                <h3>{place.name}</h3>
                <p class="mention-count">{mention_count} Erwähnung{plural}</p>
            </div>
            """
        content += '</div>'
        
        with open(output_dir / 'places.html', 'w', encoding='utf-8') as f:
            f.write(template.format(
                title="Ortsregister",
                content=content,
                date=datetime.now().strftime('%Y-%m-%d')
            ))

    def _generate_themes_page(self, output_dir: Path, template: str):
        """Generate themes index page"""
        content = '<h2>Themen</h2><div class="card-index">'
        sorted_themes = sorted(self.themes.items(), key=lambda item: item[1], reverse=True)

        for theme, count in sorted_themes:
            plural = "en" if count != 1 else ""
            content += f"""
            <div class="card">
                <h3>{theme}</h3>
                <p class="occurrence-count">{count} Vorkomm{plural}</p>
            </div>
            """
        content += '</div>'
        
        with open(output_dir / 'themes.html', 'w', encoding='utf-8') as f:
            f.write(template.format(
                title="Themen",
                content=content,
                date=datetime.now().strftime('%Y-%m-%d')
            ))

    def _generate_css(self, output_dir: Path):
        """Generate CSS stylesheet"""
        css = """
        :root {
            --primary-color: #2c3e50;
            --secondary-color: #34495e;
            --accent-color: #3498db;
            --text-color: #333;
            --bg-color: #f5f5f5;
            --card-bg: white;
        }
        
        * { box-sizing: border-box; }
        
        body {
            font-family: 'Georgia', serif;
            line-height: 1.6;
            color: var(--text-color);
            background: var(--bg-color);
            margin: 0;
            padding: 0;
        }
        
        header {
            background: var(--primary-color);
            color: white;
            padding: 1rem;
            box-shadow: 0 2px 5px rgba(0,0,0,0.1);
        }
        
        header h1 {
            margin: 0 0 1rem 0;
            text-align: center;
        }
        
        nav { text-align: center; }

        nav a {
            color: white;
            text-decoration: none;
            margin: 0 1rem;
            padding: 0.5rem;
            border-radius: 3px;
            transition: background 0.3s;
        }
        
        nav a:hover { background: rgba(255,255,255,0.1); }
        
        main {
            max-width: 900px;
            margin: 2rem auto;
            padding: 0 1rem;
        }
        
        .diary-entry {
            background: var(--card-bg);
            padding: 2rem;
            border-radius: 8px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }
        
        .entry-nav {
            margin: 1rem 0;
            padding: 1rem 0;
            border-top: 1px solid #ddd;
            border-bottom: 1px solid #ddd;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        
        .entry-content {
            margin: 2rem 0;
            font-size: 1.1rem;
            line-height: 1.8;
        }

        .entry-content p { margin: 1em 0; }
        
        .entry-metadata {
            background: #f9f9f9;
            padding: 1rem;
            border-radius: 5px;
            margin-top: 2rem;
        }
        
        .entry-metadata h3 {
            margin-top: 0;
            color: var(--secondary-color);
        }
        
        .entry-metadata ul { list-style: none; padding: 0; }
        .entry-metadata li { margin: 0.5rem 0; }
        
        .person { color: var(--accent-color); font-weight: bold; }
        .place { color: #27ae60; font-weight: bold; }
        
        .card-index {
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(250px, 1fr));
            gap: 1rem;
            margin-top: 2rem;
        }
        
        .card {
            background: var(--card-bg);
            padding: 1.5rem;
            border-radius: 8px;
            box-shadow: 0 2px 5px rgba(0,0,0,0.1);
            transition: transform 0.2s, box-shadow 0.2s;
        }
        
        .card:hover {
            transform: translateY(-2px);
            box-shadow: 0 4px 12px rgba(0,0,0,0.15);
        }
        
        .card h3 { margin-top: 0; }
        .mention-count, .occurrence-count {
            color: #666;
            font-size: 0.9rem;
        }
        
        .entries-list ul { list-style: none; padding: 0; }
        .entries-list li {
            margin: 1rem 0;
            padding: 1rem;
            background: var(--card-bg);
            border-radius: 5px;
            box-shadow: 0 2px 5px rgba(0,0,0,0.1);
            transition: transform 0.2s;
        }
        
        .entries-list li:hover { transform: translateX(5px); }
        .entries-list a {
            text-decoration: none;
            color: inherit;
            display: block;
        }
        
        .date {
            font-weight: bold;
            display: block;
            color: var(--secondary-color);
            margin-bottom: 0.5rem;
        }
        
        .preview {
            display: block;
            color: #666;
            line-height: 1.4;
        }
        
        details { margin: 1rem 0; }
        summary {
            cursor: pointer;
            padding: 0.5rem;
            background: #f0f0f0;
            border-radius: 3px;
            transition: background 0.2s;
            font-weight: bold;
        }
        
        summary:hover { background: #e0e0e0; }
        
        .stats {
            background: var(--card-bg);
            padding: 1.5rem;
            border-radius: 8px;
            margin: 2rem 0;
        }
        
        .stats ul {
            list-style: none;
            padding: 0;
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 1rem;
        }
        
        .stats li {
            padding: 1rem;
            background: #f9f9f9;
            border-radius: 5px;
            text-align: center;
            font-size: 1.1rem;
        }
        
        footer {
            background: var(--secondary-color);
            color: white;
            text-align: center;
            padding: 1rem;
            margin-top: 4rem;
        }
        
        @media (max-width: 768px) {
            .card-index { grid-template-columns: 1fr; }
            nav a {
                display: block;
                margin: 0.5rem 0;
            }
        }
        """
        
        with open(output_dir / 'style.css', 'w', encoding='utf-8') as f:
            f.write(css)
    
    def export_json(self, output_path: Path):
        """Export data as JSON for API/further processing"""
        data = {
            'metadata': self.extract_metadata(),
            'entries': {k: asdict(v) for k, v in self.entries.items()},
            'persons': {k: asdict(v) for k, v in self.persons.items()},
            'places': {k: asdict(v) for k, v in self.places.items()},
            'themes': dict(self.themes)
        }
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    
    def run(self, output_dir: str = 'edition_output'):
        """Main execution method"""
        output_path = Path(output_dir)
        
        print("Loading XML...")
        self.load_xml()
        
        print("Processing entries...")
        self.process_entries()
        
        print(f"Processed {len(self.entries)} entries")
        print(f"Found {len(self.persons)} persons")
        print(f"Found {len(self.places)} places")
        
        print("Generating HTML edition...")
        self.generate_html_edition(output_path)
        
        print("Exporting JSON...")
        self.export_json(output_path / 'data.json')
        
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