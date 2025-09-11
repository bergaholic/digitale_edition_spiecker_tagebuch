const placesData = [
  {
    "name": "Barmen",
    "lat": 51.2667,
    "lon": 7.1833,
    "popup": "<strong>Barmen</strong><br><hr><a href=\"entry_entry-1905-10-11.html\">11. October 1905</a><br>"
  },
  {
    "name": "Missionshauses",
    "lat": 51.265,
    "lon": 7.18,
    "popup": "<strong>Missionshauses</strong><br><hr><a href=\"entry_entry-1905-10-11.html\">11. October 1905</a><br>"
  },
  {
    "name": "Barmen-Loh",
    "lat": 51.2611,
    "lon": 7.1717,
    "popup": "<strong>Barmen-Loh</strong><br><hr><a href=\"entry_entry-1905-10-11.html\">11. October 1905</a><br>"
  },
  {
    "name": "Hagen",
    "lat": 51.3592,
    "lon": 7.475,
    "popup": "<strong>Hagen</strong><br><hr><a href=\"entry_entry-1905-10-11.html\">11. October 1905</a><br>"
  },
  {
    "name": "G\u00fctersloh",
    "lat": 51.9061,
    "lon": 8.3783,
    "popup": "<strong>G\u00fctersloh</strong><br><hr><a href=\"entry_entry-1905-10-11.html\">11. October 1905</a><br>"
  },
  {
    "name": "Johanneum",
    "lat": 51.908,
    "lon": 8.38,
    "popup": "<strong>Johanneum</strong><br><hr><a href=\"entry_entry-1905-10-11.html\">11. October 1905</a><br>"
  },
  {
    "name": "Swakopmund",
    "lat": -22.6811,
    "lon": 14.5294,
    "popup": "<strong>Swakopmund</strong><br><hr><a href=\"entry_entry-1905-10-11.html\">11. October 1905</a><br><a href=\"entry_entry-1905-10-16.html\">16. October 1905</a><br>"
  },
  {
    "name": "Herford",
    "lat": 52.1153,
    "lon": 8.6758,
    "popup": "<strong>Herford</strong><br><hr><a href=\"entry_entry-1905-10-11.html\">11. October 1905</a><br>"
  },
  {
    "name": "Vlissingen",
    "lat": 51.45,
    "lon": 3.5833,
    "popup": "<strong>Vlissingen</strong><br><hr><a href=\"entry_entry-1905-10-11.html\">11. October 1905</a><br>"
  },
  {
    "name": "Finsbury Square 28",
    "lat": 51.5213,
    "lon": -0.0864,
    "popup": "<strong>Finsbury Square 28</strong><br><hr><a href=\"entry_entry-1905-10-11.html\">11. October 1905</a><br><a href=\"entry_entry-1905-10-14.html\">14. October 1905</a><br>"
  },
  {
    "name": "Waterloo Station",
    "lat": 51.5032,
    "lon": -0.1122,
    "popup": "<strong>Waterloo Station</strong><br><hr><a href=\"entry_entry-1905-10-14.html\">14. October 1905</a><br>"
  },
  {
    "name": "L\u00fcderitzbucht",
    "lat": -26.6482,
    "lon": 15.1599,
    "popup": "<strong>L\u00fcderitzbucht</strong><br><hr><a href=\"entry_entry-1905-10-16.html\">16. October 1905</a><br><a href=\"entry_entry-1905-10-19.html\">19. October 1905</a><br><a href=\"entry_entry-1905-10-24.html\">24. October 1905</a><br>"
  },
  {
    "name": "Madeira",
    "lat": 32.65,
    "lon": -16.9,
    "popup": "<strong>Madeira</strong><br><hr><a href=\"entry_entry-1905-10-18.html\">18. October 1905</a><br>"
  },
  {
    "name": "Kapstadt",
    "lat": -33.9249,
    "lon": 18.4241,
    "popup": "<strong>Kapstadt</strong><br><hr><a href=\"entry_entry-1905-10-18.html\">18. October 1905</a><br><a href=\"entry_entry-1905-10-23.html\">23. October 1905</a><br><a href=\"entry_entry-1905-10-24.html\">24. October 1905</a><br><a href=\"entry_entry-1905-10-28.html\">28. October 1905</a><br><a href=\"entry_entry-1905-10-31.html\">31. October 1905</a><br>"
  },
  {
    "name": "Stellenbosch",
    "lat": -33.9373,
    "lon": 18.8633,
    "popup": "<strong>Stellenbosch</strong><br><hr><a href=\"entry_entry-1905-10-23.html\">23. October 1905</a><br><a href=\"entry_entry-1905-10-25.html\">25. October 1905</a><br><a href=\"entry_entry-1905-10-29.html\">29. October 1905</a><br><a href=\"entry_entry-1905-10-31.html\">31. October 1905</a><br>"
  },
  {
    "name": "Windhuk",
    "lat": -22.5609,
    "lon": 17.0832,
    "popup": "<strong>Windhuk</strong><br><hr><a href=\"entry_entry-1905-10-24.html\">24. October 1905</a><br><a href=\"entry_entry-1905-10-27.html\">27. October 1905</a><br><a href=\"entry_entry-1905-10-29.html\">29. October 1905</a><br>"
  },
  {
    "name": "Saron",
    "lat": -33.175,
    "lon": 19.0333,
    "popup": "<strong>Saron</strong><br><hr><a href=\"entry_entry-1905-10-25.html\">25. October 1905</a><br><a href=\"entry_entry-1905-10-31.html\">31. October 1905</a><br>"
  },
  {
    "name": "Wupperthal",
    "lat": -32.2917,
    "lon": 19.225,
    "popup": "<strong>Wupperthal</strong><br><hr><a href=\"entry_entry-1905-10-31.html\">31. October 1905</a><br>"
  },
  {
    "name": "Tulbagh",
    "lat": -33.2861,
    "lon": 19.1389,
    "popup": "<strong>Tulbagh</strong><br><hr><a href=\"entry_entry-1905-10-31.html\">31. October 1905</a><br>"
  },
  {
    "name": "Steinthal",
    "lat": -33.15,
    "lon": 19.1167,
    "popup": "<strong>Steinthal</strong><br><hr><a href=\"entry_entry-1905-10-31.html\">31. October 1905</a><br>"
  },
  {
    "name": "Okahandja",
    "lat": -21.9833,
    "lon": 16.9167,
    "popup": "<strong>Okahandja</strong><br><hr><a href=\"entry_entry-1905-10-31.html\">31. October 1905</a><br>"
  }
];