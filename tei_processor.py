#!/usr/bin/env python3
"""
TEI XML Diary Processor for Digital Edition
Converts TEI XML diary entries into HTML/JS/CSS for a single-page application
"""

import xml.etree.ElementTree as ET
import json
import re
from pathlib import Path
from datetime import datetime

class TEIDiaryProcessor:
    def __init__(self, xml_file):
        """Initialize the processor with the TEI XML file."""
        self.xml_file = xml_file
        self.namespace = {'tei': 'http://www.tei-c.org/ns/1.0'}
        self.tree = None
        self.root = None
        self.entries = []
        self.persons = {}
        self.places = {}
        
    def load_xml(self):
        """Load and parse the XML file."""
        # Parse the XML file
        self.tree = ET.parse(self.xml_file)
        self.root = self.tree.getroot()
        
        # If root has namespace, register it
        if self.root.tag.startswith('{'):
            # Extract namespace from root tag
            ns = self.root.tag.split('}')[0][1:]
            self.namespace = {'tei': ns}
    
    def extract_text_with_markup(self, element, parent_ns=''):
        """Recursively extract text with inline markup preserved as HTML."""
        if element is None:
            return ''
        
        # Build the namespace prefix for finding elements
        ns = parent_ns or ('{' + self.namespace.get('tei', '') + '}' if self.namespace.get('tei') else '')
        
        html_parts = []
        
        # Add the element's text if it exists
        if element.text:
            html_parts.append(element.text)
        
        # Process all child elements
        for child in element:
            tag_name = child.tag.replace(ns, '')
            
            if tag_name == 'placeName':
                ref = child.get('ref', '')
                place_text = child.text or ''
                self.places[ref] = place_text
                html_parts.append(f'<span class="place" data-ref="{ref}">{place_text}</span>')
                
            elif tag_name == 'persName':
                ref = child.get('ref', '')
                person_text = child.text or ''
                self.persons[ref] = person_text
                html_parts.append(f'<span class="person" data-ref="{ref}">{person_text}</span>')
                
            elif tag_name == 'bibl':
                bibl_text = child.text or ''
                html_parts.append(f'<span class="biblical-ref">{bibl_text}</span>')
                
            elif tag_name == 'quote':
                quote_text = child.text or ''
                html_parts.append(f'<q class="quote">{quote_text}</q>')
                
            elif tag_name == 'name' and child.get('type') == 'ship':
                ship_name = child.text or ''
                html_parts.append(f'<span class="ship-name">{ship_name}</span>')
                
            elif tag_name == 'date':
                date_text = child.text or ''
                when = child.get('when', '')
                html_parts.append(f'<time datetime="{when}">{date_text}</time>')
                
            else:
                # For other elements, recursively process
                html_parts.append(self.extract_text_with_markup(child, ns))
            
            # Add tail text after the element
            if child.tail:
                html_parts.append(child.tail)
        
        return ''.join(html_parts)
    
    def process_entries(self):
        """Extract all diary entries from the XML."""
        # Try different namespace approaches
        for ns_prefix in ['', '{http://www.tei-c.org/ns/1.0}']:
            # Find the diary month container
            diary_month = self.root.find(f'.//{ns_prefix}div[@type="diary-month"]')
            if not diary_month:
                diary_month = self.root.find('.//body/div[@type="diary-month"]')
            
            if diary_month:
                # Extract all entries
                entries = diary_month.findall(f'.//{ns_prefix}div[@type="entry"]')
                if not entries:
                    entries = diary_month.findall('.//div[@type="entry"]')
                
                for entry in entries:
                    entry_data = self.process_single_entry(entry, ns_prefix)
                    if entry_data:
                        self.entries.append(entry_data)
                
                if self.entries:
                    break
        
        # Sort entries by date
        self.entries.sort(key=lambda x: x.get('date_iso', ''))
        
    def process_single_entry(self, entry, ns_prefix=''):
        """Process a single diary entry."""
        entry_id = entry.get('{http://www.w3.org/XML/1998/namespace}id') or entry.get('xml:id') or entry.get('id', '')
        
        # Extract date
        dateline = entry.find(f'.//{ns_prefix}dateline')
        if not dateline:
            dateline = entry.find('.//dateline')
        
        date_elem = None
        date_text = ''
        date_iso = ''
        
        if dateline is not None:
            date_elem = dateline.find(f'.//{ns_prefix}date')
            if not date_elem:
                date_elem = dateline.find('.//date')
            
            if date_elem is not None:
                date_text = date_elem.text or ''
                date_iso = date_elem.get('when', '')
        
        # Extract paragraphs
        paragraphs = []
        for p in entry.findall(f'.//{ns_prefix}p'):
            para_html = self.extract_text_with_markup(p, ns_prefix)
            if para_html:
                paragraphs.append(para_html)
        
        # If no paragraphs found with namespace, try without
        if not paragraphs:
            for p in entry.findall('.//p'):
                para_html = self.extract_text_with_markup(p)
                if para_html:
                    paragraphs.append(para_html)
        
        return {
            'id': entry_id,
            'date_text': date_text,
            'date_iso': date_iso,
            'paragraphs': paragraphs
        }
    
    def generate_html(self):
        """Generate the index.html file."""
        html_template = '''<!DOCTYPE html>
<html lang="de">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Tagebuch Oktober 1905 - Digitale Edition</title>
    <link rel="stylesheet" href="style.css">
</head>
<body>
    <div id="app">
        <header>
            <h1>Tagebuch Oktober 1905</h1>
            <nav>
                <button id="prev-entry" aria-label="Vorheriger Eintrag">←</button>
                <select id="entry-selector" aria-label="Eintrag auswählen">
                    <option value="">Eintrag wählen...</option>
                </select>
                <button id="next-entry" aria-label="Nächster Eintrag">→</button>
            </nav>
        </header>
        
        <main>
            <div id="entry-container">
                <article id="current-entry">
                    <!-- Entry content will be loaded here -->
                </article>
            </div>
            
            <aside id="sidebar">
                <section id="persons-list">
                    <h2>Personen</h2>
                    <ul id="persons-index"></ul>
                </section>
                
                <section id="places-list">
                    <h2>Orte</h2>
                    <ul id="places-index"></ul>
                </section>
            </aside>
        </main>
        
        <footer>
            <p>Digitale Edition - TEI XML Tagebuch</p>
        </footer>
    </div>
    
    <script src="app.js"></script>
</body>
</html>'''
        
        with open('index.html', 'w', encoding='utf-8') as f:
            f.write(html_template)
    
    def generate_css(self):
        """Generate the style.css file."""
        css_content = '''/* Reset and Base Styles */
* {
    margin: 0;
    padding: 0;
    box-sizing: border-box;
}

body {
    font-family: 'Georgia', serif;
    line-height: 1.6;
    color: #333;
    background: #f5f5f5;
}

#app {
    max-width: 1400px;
    margin: 0 auto;
    background: white;
    min-height: 100vh;
    box-shadow: 0 0 20px rgba(0,0,0,0.1);
}

/* Header */
header {
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    color: white;
    padding: 2rem;
}

header h1 {
    font-size: 2.5rem;
    margin-bottom: 1rem;
    text-shadow: 2px 2px 4px rgba(0,0,0,0.2);
}

nav {
    display: flex;
    gap: 1rem;
    align-items: center;
}

nav button {
    background: rgba(255,255,255,0.2);
    border: 2px solid white;
    color: white;
    padding: 0.5rem 1rem;
    font-size: 1.2rem;
    cursor: pointer;
    border-radius: 5px;
    transition: all 0.3s;
}

nav button:hover {
    background: rgba(255,255,255,0.3);
}

nav select {
    padding: 0.5rem;
    font-size: 1rem;
    border-radius: 5px;
    border: none;
    flex-grow: 1;
    max-width: 300px;
}

/* Main Layout */
main {
    display: grid;
    grid-template-columns: 1fr 300px;
    gap: 2rem;
    padding: 2rem;
}

/* Entry Container */
#entry-container {
    background: white;
    padding: 2rem;
    border-radius: 10px;
    box-shadow: 0 2px 10px rgba(0,0,0,0.1);
}

#current-entry {
    font-size: 1.1rem;
    line-height: 1.8;
}

#current-entry h2 {
    color: #667eea;
    margin-bottom: 1.5rem;
    padding-bottom: 0.5rem;
    border-bottom: 2px solid #667eea;
}

#current-entry p {
    margin-bottom: 1.5rem;
    text-align: justify;
}

/* Inline Elements */
.person {
    color: #e74c3c;
    font-weight: 500;
    cursor: pointer;
    border-bottom: 1px dotted #e74c3c;
}

.person:hover {
    background: #ffe5e5;
}

.place {
    color: #3498db;
    font-weight: 500;
    cursor: pointer;
    border-bottom: 1px dotted #3498db;
}

.place:hover {
    background: #e5f2ff;
}

.biblical-ref {
    color: #27ae60;
    font-style: italic;
}

.quote {
    font-style: italic;
    color: #555;
}

.ship-name {
    font-variant: small-caps;
    font-weight: bold;
}

time {
    font-weight: bold;
    color: #8e44ad;
}

/* Sidebar */
#sidebar {
    background: #f8f9fa;
    padding: 1.5rem;
    border-radius: 10px;
    height: fit-content;
    position: sticky;
    top: 2rem;
}

#sidebar h2 {
    color: #667eea;
    margin-bottom: 1rem;
    font-size: 1.3rem;
}

#sidebar ul {
    list-style: none;
    max-height: 300px;
    overflow-y: auto;
}

#sidebar li {
    padding: 0.5rem;
    cursor: pointer;
    transition: background 0.3s;
    border-radius: 5px;
}

#sidebar li:hover {
    background: #e9ecef;
}

#persons-list {
    margin-bottom: 2rem;
}

/* Footer */
footer {
    background: #2c3e50;
    color: white;
    text-align: center;
    padding: 1rem;
}

/* Responsive Design */
@media (max-width: 768px) {
    main {
        grid-template-columns: 1fr;
    }
    
    #sidebar {
        position: static;
    }
    
    header h1 {
        font-size: 1.8rem;
    }
    
    nav {
        flex-wrap: wrap;
    }
}

/* Loading State */
.loading {
    text-align: center;
    padding: 3rem;
    color: #999;
}

/* Highlight Animation */
@keyframes highlight {
    0% { background: yellow; }
    100% { background: transparent; }
}

.highlight {
    animation: highlight 2s ease-out;
}'''
        
        with open('style.css', 'w', encoding='utf-8') as f:
            f.write(css_content)
    
    def generate_js(self):
        """Generate the app.js file with the diary data embedded."""
        js_template = '''// Diary Data
const diaryData = %s;

// State Management
let currentEntryIndex = 0;

// DOM Elements
const entryContainer = document.getElementById('current-entry');
const entrySelector = document.getElementById('entry-selector');
const prevButton = document.getElementById('prev-entry');
const nextButton = document.getElementById('next-entry');
const personsIndex = document.getElementById('persons-index');
const placesIndex = document.getElementById('places-index');

// Initialize Application
function init() {
    populateEntrySelector();
    populateIndices();
    loadEntry(0);
    setupEventListeners();
}

// Populate Entry Selector
function populateEntrySelector() {
    diaryData.entries.forEach((entry, index) => {
        const option = document.createElement('option');
        option.value = index;
        option.textContent = entry.date_text || `Eintrag ${index + 1}`;
        entrySelector.appendChild(option);
    });
}

// Populate Person and Place Indices
function populateIndices() {
    // Persons
    const persons = diaryData.persons;
    Object.keys(persons).forEach(ref => {
        if (ref && persons[ref]) {
            const li = document.createElement('li');
            li.textContent = persons[ref];
            li.dataset.ref = ref;
            li.onclick = () => highlightElements('person', ref);
            personsIndex.appendChild(li);
        }
    });
    
    // Places
    const places = diaryData.places;
    Object.keys(places).forEach(ref => {
        if (ref && places[ref]) {
            const li = document.createElement('li');
            li.textContent = places[ref];
            li.dataset.ref = ref;
            li.onclick = () => highlightElements('place', ref);
            placesIndex.appendChild(li);
        }
    });
}

// Load Entry
function loadEntry(index) {
    if (index < 0 || index >= diaryData.entries.length) return;
    
    currentEntryIndex = index;
    const entry = diaryData.entries[index];
    
    // Build HTML
    let html = `<h2>${entry.date_text}</h2>`;
    entry.paragraphs.forEach(p => {
        html += `<p>${p}</p>`;
    });
    
    entryContainer.innerHTML = html;
    entrySelector.value = index;
    
    // Update navigation buttons
    prevButton.disabled = index === 0;
    nextButton.disabled = index === diaryData.entries.length - 1;
    
    // Scroll to top
    entryContainer.scrollIntoView({ behavior: 'smooth' });
    
    // Add click handlers to persons and places
    setupInlineClickHandlers();
}

// Setup Inline Click Handlers
function setupInlineClickHandlers() {
    document.querySelectorAll('.person').forEach(el => {
        el.onclick = () => {
            const ref = el.dataset.ref;
            showTooltip(el, 'Person: ' + (diaryData.persons[ref] || ref));
        };
    });
    
    document.querySelectorAll('.place').forEach(el => {
        el.onclick = () => {
            const ref = el.dataset.ref;
            showTooltip(el, 'Ort: ' + (diaryData.places[ref] || ref));
        };
    });
}

// Show Tooltip
function showTooltip(element, text) {
    // Remove existing tooltips
    document.querySelectorAll('.tooltip').forEach(t => t.remove());
    
    const tooltip = document.createElement('div');
    tooltip.className = 'tooltip';
    tooltip.textContent = text;
    tooltip.style.cssText = `
        position: absolute;
        background: #333;
        color: white;
        padding: 0.5rem;
        border-radius: 5px;
        font-size: 0.9rem;
        z-index: 1000;
        pointer-events: none;
    `;
    
    document.body.appendChild(tooltip);
    
    const rect = element.getBoundingClientRect();
    tooltip.style.left = rect.left + 'px';
    tooltip.style.top = (rect.bottom + 5) + 'px';
    
    setTimeout(() => tooltip.remove(), 3000);
}

// Highlight Elements
function highlightElements(type, ref) {
    document.querySelectorAll(`.${type}[data-ref="${ref}"]`).forEach(el => {
        el.classList.add('highlight');
        setTimeout(() => el.classList.remove('highlight'), 2000);
    });
}

// Setup Event Listeners
function setupEventListeners() {
    entrySelector.addEventListener('change', (e) => {
        loadEntry(parseInt(e.target.value));
    });
    
    prevButton.addEventListener('click', () => {
        if (currentEntryIndex > 0) {
            loadEntry(currentEntryIndex - 1);
        }
    });
    
    nextButton.addEventListener('click', () => {
        if (currentEntryIndex < diaryData.entries.length - 1) {
            loadEntry(currentEntryIndex + 1);
        }
    });
    
    // Keyboard navigation
    document.addEventListener('keydown', (e) => {
        if (e.key === 'ArrowLeft' && currentEntryIndex > 0) {
            loadEntry(currentEntryIndex - 1);
        } else if (e.key === 'ArrowRight' && currentEntryIndex < diaryData.entries.length - 1) {
            loadEntry(currentEntryIndex + 1);
        }
    });
}

// Start the application when DOM is ready
document.addEventListener('DOMContentLoaded', init);'''
        
        # Create the data object
        data = {
            'entries': self.entries,
            'persons': self.persons,
            'places': self.places
        }
        
        # Write the JS file with embedded data
        js_content = js_template % json.dumps(data, ensure_ascii=False, indent=2)
        
        with open('app.js', 'w', encoding='utf-8') as f:
            f.write(js_content)
    
    def process(self):
        """Main processing method."""
        print("Loading XML file...")
        self.load_xml()
        
        print("Processing diary entries...")
        self.process_entries()
        
        print(f"Found {len(self.entries)} entries")
        print(f"Found {len(self.persons)} unique persons")
        print(f"Found {len(self.places)} unique places")
        
        print("Generating HTML...")
        self.generate_html()
        
        print("Generating CSS...")
        self.generate_css()
        
        print("Generating JavaScript...")
        self.generate_js()
        
        print("Digital edition files created successfully!")
        print("Files created: index.html, style.css, app.js")


def main():
    """Main function to run the processor."""
    import sys
    
    if len(sys.argv) != 2:
        print("Usage: python tei_processor.py <xml_file>")
        sys.exit(1)
    
    xml_file = sys.argv[1]
    
    if not Path(xml_file).exists():
        print(f"Error: File '{xml_file}' not found")
        sys.exit(1)
    
    processor = TEIDiaryProcessor(xml_file)
    processor.process()


if __name__ == "__main__":
    main()