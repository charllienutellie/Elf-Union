const catalog = {
  "version": 1,
  "currency": "coins",
  "slots": [
    "companion",
    "background",
    "hat",
    "body",
    "neck"
  ],
  "seasons": [
    {
      "id": "always",
      "name": "Always available"
    },
    {
      "id": "christmas-2026",
      "name": "Christmas Collection 2026",
      "starts": "2026-12-01T00:00:00+08:00",
      "ends": "2026-12-31T23:59:00+08:00",
      "accent": "#c8102e",
      "banner": "Christmas Collection 2026 · limited time"
    },
    {
      "id": "lny-2027",
      "name": "Lunar New Year 2027",
      "status": "coming_soon",
      "accent": "#d97706",
      "banner": "Lunar New Year 2027 · coming soon"
    }
  ],
  "items": [
    {
      "id": "otter",
      "name": "Ollie the Otter",
      "slot": "companion",
      "price": 0,
      "season": "always",
      "limited": false,
      "min_level": 1,
      "starter": true,
      "status": "available",
      "description": "Playful and chill. A free starter companion.",
      "art": {
        "png": "assets/companions/otter/cosy.png",
        "svg": "otter"
      }
    },
    {
      "id": "red-panda",
      "name": "Maple the Red Panda",
      "slot": "companion",
      "price": 0,
      "season": "always",
      "limited": false,
      "min_level": 1,
      "starter": true,
      "status": "available",
      "description": "Curious and cheeky. A free starter companion.",
      "art": {
        "png": "assets/companions/red-panda/cosy.png",
        "svg": "red-panda"
      }
    },
    {
      "id": "bunny",
      "name": "Tofu the Bunny",
      "slot": "companion",
      "price": 0,
      "season": "always",
      "limited": false,
      "min_level": 1,
      "starter": true,
      "status": "available",
      "description": "Calm and cosy. A free starter companion.",
      "art": {
        "png": "assets/companions/bunny/cosy.png",
        "svg": "bunny"
      }
    },
    {
      "id": "penguin",
      "name": "Pip the Penguin",
      "slot": "companion",
      "price": 100,
      "season": "christmas-2026",
      "limited": true,
      "min_level": 1,
      "starter": false,
      "status": "available",
      "description": "Christmas 2026 only. Yours forever once bought.",
      "art": {
        "png": "assets/companions/penguin/cosy.png",
        "svg": "penguin"
      }
    },
    {
      "id": "reindeer",
      "name": "Rudy the Reindeer",
      "slot": "companion",
      "price": 120,
      "season": "christmas-2026",
      "limited": true,
      "min_level": 1,
      "starter": false,
      "status": "available",
      "description": "Christmas 2026 only. Yours forever once bought.",
      "art": {
        "png": "assets/companions/reindeer/cosy.png",
        "svg": "reindeer"
      }
    },
    {
      "id": "polar-bear",
      "name": "Polar the Polar Bear",
      "slot": "companion",
      "price": 180,
      "season": "christmas-2026",
      "limited": true,
      "min_level": 1,
      "starter": false,
      "status": "available",
      "description": "Christmas 2026 only. Yours forever once bought.",
      "art": {
        "png": "assets/companions/polar-bear/cosy.png",
        "svg": "polar-bear"
      }
    },
    {
      "id": "dragon",
      "name": "Ember the Dragon",
      "slot": "companion",
      "price": 0,
      "season": "lny-2027",
      "limited": true,
      "min_level": 1,
      "starter": false,
      "status": "coming_soon",
      "description": "Arrives for Lunar New Year 2027.",
      "art": {
        "png": "assets/companions/dragon/cosy.png",
        "svg": "dragon"
      }
    },
    {
      "id": "cosy-room",
      "name": "Cosy room",
      "slot": "background",
      "price": 0,
      "season": "always",
      "limited": false,
      "min_level": 1,
      "starter": true,
      "status": "available",
      "description": "Your companion's home, all year round.",
      "art": {
        "png": "assets/backgrounds/cosy-room.jpg",
        "svg": "cosy-room"
      }
    },
    {
      "id": "winter-workshop",
      "name": "Winter Workshop",
      "slot": "background",
      "price": 0,
      "season": "christmas-2026",
      "limited": true,
      "min_level": 1,
      "starter": false,
      "status": "available",
      "description": "Free this season: snow outside, fairy lights inside.",
      "art": {
        "png": "assets/backgrounds/winter-workshop.jpg",
        "svg": "winter-workshop"
      }
    },
    {
      "id": "snowy-night",
      "name": "Snowy night",
      "slot": "background",
      "price": 30,
      "season": "christmas-2026",
      "limited": true,
      "min_level": 1,
      "starter": false,
      "status": "available",
      "description": "Soft snowfall under a starry sky.",
      "art": {
        "png": "assets/backgrounds/snowy-night.jpg",
        "svg": "snowy-night"
      }
    },
    {
      "id": "snow-globe",
      "name": "Snow globe",
      "slot": "background",
      "price": 50,
      "season": "christmas-2026",
      "limited": true,
      "min_level": 1,
      "starter": false,
      "status": "available",
      "description": "Your companion inside a shaken snow globe.",
      "art": {
        "png": "assets/backgrounds/snow-globe.jpg",
        "svg": "snow-globe"
      }
    },
    {
      "id": "northern-lights",
      "name": "Northern lights",
      "slot": "background",
      "price": 80,
      "season": "christmas-2026",
      "limited": true,
      "min_level": 3,
      "starter": false,
      "status": "available",
      "description": "Green and purple aurora over the North Pole.",
      "art": {
        "png": "assets/backgrounds/northern-lights.jpg",
        "svg": "northern-lights"
      }
    },
    {
      "id": "lantern-street",
      "name": "Lantern street",
      "slot": "background",
      "price": 0,
      "season": "lny-2027",
      "limited": true,
      "min_level": 1,
      "starter": false,
      "status": "coming_soon",
      "description": "Red lanterns for Lunar New Year 2027.",
      "art": {
        "png": "assets/backgrounds/lantern-street.jpg",
        "svg": "lantern-street"
      }
    },
    {
      "id": "santa-hat",
      "name": "Santa hat",
      "slot": "hat",
      "price": 20,
      "season": "christmas-2026",
      "limited": true,
      "min_level": 1,
      "starter": false,
      "status": "available",
      "description": "The classic.",
      "art": {
        "png": null,
        "svg": "santa-hat"
      }
    },
    {
      "id": "elf-hat",
      "name": "Elf hat",
      "slot": "hat",
      "price": 25,
      "season": "christmas-2026",
      "limited": true,
      "min_level": 1,
      "starter": false,
      "status": "available",
      "description": "Join the union in style.",
      "art": {
        "png": null,
        "svg": "elf-hat"
      }
    },
    {
      "id": "antlers",
      "name": "Antler headband",
      "slot": "hat",
      "price": 35,
      "season": "christmas-2026",
      "limited": true,
      "min_level": 1,
      "starter": false,
      "status": "available",
      "description": "For companions who wish they were reindeer.",
      "art": {
        "png": null,
        "svg": "antlers"
      }
    },
    {
      "id": "beanie",
      "name": "Beanie",
      "slot": "hat",
      "price": 15,
      "season": "always",
      "limited": false,
      "min_level": 1,
      "starter": false,
      "status": "available",
      "description": "Warm all year.",
      "art": {
        "png": null,
        "svg": "beanie"
      }
    },
    {
      "id": "ugly-sweater",
      "name": "Ugly Xmas sweater",
      "slot": "body",
      "price": 40,
      "season": "christmas-2026",
      "limited": true,
      "min_level": 1,
      "starter": false,
      "status": "available",
      "description": "Loud, proud and very warm.",
      "art": {
        "png": null,
        "svg": "ugly-sweater"
      }
    },
    {
      "id": "hoodie",
      "name": "Cosy hoodie",
      "slot": "body",
      "price": 30,
      "season": "always",
      "limited": false,
      "min_level": 1,
      "starter": false,
      "status": "available",
      "description": "For long study nights (that still end on time).",
      "art": {
        "png": null,
        "svg": "hoodie"
      }
    },
    {
      "id": "red-packet-outfit",
      "name": "Red-packet outfit",
      "slot": "body",
      "price": 0,
      "season": "lny-2027",
      "limited": true,
      "min_level": 1,
      "starter": false,
      "status": "coming_soon",
      "description": "Arrives for Lunar New Year 2027.",
      "art": {
        "png": null,
        "svg": "red-packet-outfit"
      }
    },
    {
      "id": "starter-scarf",
      "name": "Starter scarf",
      "slot": "neck",
      "price": 0,
      "season": "always",
      "limited": false,
      "min_level": 1,
      "starter": true,
      "status": "available",
      "description": "Pick your colour when you start.",
      "art": {
        "png": null,
        "svg": "starter-scarf"
      },
      "colours": [
        "red",
        "green",
        "navy"
      ]
    },
    {
      "id": "candy-cane-scarf",
      "name": "Candy-cane scarf",
      "slot": "neck",
      "price": 15,
      "season": "christmas-2026",
      "limited": true,
      "min_level": 1,
      "starter": false,
      "status": "available",
      "description": "Striped and festive.",
      "art": {
        "png": null,
        "svg": "candy-cane-scarf"
      }
    },
    {
      "id": "golden-bell",
      "name": "Golden bell",
      "slot": "neck",
      "price": 60,
      "season": "christmas-2026",
      "limited": true,
      "min_level": 3,
      "starter": false,
      "status": "available",
      "description": "Jingles when your companion is cosy.",
      "art": {
        "png": null,
        "svg": "golden-bell"
      }
    },
    {
      "id": "cat",
      "name": "Mochi the Cat",
      "slot": "companion",
      "price": 50,
      "season": "always",
      "limited": false,
      "min_level": 1,
      "starter": false,
      "status": "available",
      "description": "Year-round friend",
      "art": {
        "png": "assets/companions/cat/cosy.png",
        "svg": "cat"
      }
    },
    {
      "id": "panda",
      "name": "Bao the Panda",
      "slot": "companion",
      "price": 60,
      "season": "always",
      "limited": false,
      "min_level": 1,
      "starter": false,
      "status": "available",
      "description": "Year-round friend",
      "art": {
        "png": "assets/companions/panda/cosy.png",
        "svg": "panda"
      }
    },
    {
      "id": "frog",
      "name": "Matcha the Frog",
      "slot": "companion",
      "price": 70,
      "season": "always",
      "limited": false,
      "min_level": 1,
      "starter": false,
      "status": "available",
      "description": "Year-round friend",
      "art": {
        "png": "assets/companions/frog/cosy.png",
        "svg": "frog"
      }
    },
    {
      "id": "koala",
      "name": "Koko the Koala",
      "slot": "companion",
      "price": 80,
      "season": "always",
      "limited": false,
      "min_level": 1,
      "starter": false,
      "status": "available",
      "description": "Year-round friend",
      "art": {
        "png": "assets/companions/koala/cosy.png",
        "svg": "koala"
      }
    },
    {
      "id": "duck",
      "name": "Butter the Duck",
      "slot": "companion",
      "price": 55,
      "season": "always",
      "limited": false,
      "min_level": 1,
      "starter": false,
      "status": "available",
      "description": "Year-round friend",
      "art": {
        "png": "assets/companions/duck/cosy.png",
        "svg": "duck"
      }
    },
    {
      "id": "fox",
      "name": "Fynn the Fox",
      "slot": "companion",
      "price": 90,
      "season": "always",
      "limited": false,
      "min_level": 1,
      "starter": false,
      "status": "available",
      "description": "Year-round friend",
      "art": {
        "png": "assets/companions/fox/cosy.png",
        "svg": "fox"
      }
    },
    {
      "id": "pig",
      "name": "Peach the Piglet",
      "slot": "companion",
      "price": 65,
      "season": "always",
      "limited": false,
      "min_level": 1,
      "starter": false,
      "status": "available",
      "description": "Year-round friend",
      "art": {
        "png": "assets/companions/pig/cosy.png",
        "svg": "pig"
      }
    }
  ],
  "demo_profile": {
    "companion": "otter",
    "coins": 110,
    "xp": 70,
    "streak": 2,
    "owned": [
      "bunny",
      "red-panda",
      "otter",
      "cosy-room",
      "winter-workshop",
      "starter-scarf",
      "santa-hat"
    ],
    "equipped": {
      "companion": "otter",
      "background": "winter-workshop",
      "hat": "santa-hat",
      "body": null,
      "neck": null
    },
    "scarf_colour": "red"
  }
}