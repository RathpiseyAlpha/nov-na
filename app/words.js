// The name of the guide and every word on the front page. Khmer wording still has to be read by a native speaker.
export const NAME = 'NovNa';          // នៅណា, “Where is it?”. The Khmer name stands beside it in index.html
export const W = {
  en: {
    title: 'Know the way before you arrive', lead: 'A 3D guide to large places that are new to you: campuses, hospitals, markets, museums and stations. Nothing to install.',
    search: 'Where do you want to go?', hint: 'A place, or something inside it', clear: 'Clear the search', results: 'Results', open1: 'Open now', none: (q) => `Nothing found for “${q}”.`, tip: 'Try the name of a place, or a word like “toilets” or “parking”.',
    places: 'Places', how: 'How it works', other: 'ខ្មែរ', all: 'All', one: 'One place is open now. New places will be added here.', many: (n) => `${n} places are open. Choose one to see its map.`, some: (n) => (n === 1 ? '1 place' : `${n} places`),
    open: 'Open the map', find: 'You can find',
    steps: 'From the street to the right door', s: [['Choose a place', 'Then say what you are looking for: a building, food, toilets or parking.'], ['Follow the blue line', 'It starts at the entrance you use and stays on paths you can walk.'], ['Look for yellow', 'Where you are going is the only yellow thing on the map.']],
    kind: { campus: 'Campus', hospital: 'Hospital', office: 'Public office', museum: 'Museum', market: 'Market', station: 'Station', other: 'Place' }, notyet: 'No place of this kind is open yet.', start: 'Entrance', goal: 'Where you are going',
    kinds: { campus: 'Campuses', hospital: 'Hospitals', office: 'Public offices', museum: 'Museums', market: 'Markets and malls', station: 'Stations', other: 'Other places' },
    things: { building: 'Buildings', food: 'Food', toilet: 'Toilets', office: 'Offices', parking: 'Parking', sport: 'Sport', gate: 'Entrances' },
    opening: (n) => `Opening ${n}`, once: 'The 3D map loads once, then moves freely.', failed: 'The map did not open', again: 'Check your connection, then try again.', retry: 'Try again', back: 'Back to all places', broken: 'The list of places did not load. Check your connection and reload the page.',
    now: 'The maps show the outside of buildings. Rooms are not on them yet.', town: 'The town in the pictures is an example, not a real place.', credits: 'Map sources',
  },
  km: {
    title: 'ស្គាល់ផ្លូវ មុនពេលទៅដល់', lead: 'ផែនទី 3D សម្រាប់កន្លែងធំៗដែលអ្នកទៅលើកដំបូង៖ សាលា មន្ទីរពេទ្យ ផ្សារ សារមន្ទីរ និងស្ថានីយ។ មិនបាច់ដំឡើងអ្វីទេ។',
    search: 'ចង់ទៅណា?', hint: 'កន្លែង ឬអ្វីមួយនៅក្នុងនោះ', clear: 'លុបការស្វែងរក', results: 'លទ្ធផល', open1: 'បើកហើយ', none: (q) => `រកមិនឃើញ «${q}» ទេ។`, tip: 'សាកវាយឈ្មោះកន្លែង ឬពាក្យដូចជា «បង្គន់» ឬ «ចំណត»។',
    places: 'កន្លែង', how: 'របៀបប្រើ', other: 'English', all: 'ទាំងអស់', one: 'ឥឡូវនេះមានកន្លែងមួយ។ កន្លែងថ្មីៗនឹងបន្ថែមនៅទីនេះ។', many: (n) => `មាន ${n} កន្លែង។ ជ្រើសមួយ ដើម្បីមើលផែនទី។`, some: (n) => `${n} កន្លែង`,
    open: 'បើកផែនទី', find: 'អាចរក',
    steps: 'ពីផ្លូវធំ រហូតដល់មុខទ្វារ', s: [['ជ្រើសកន្លែង', 'រួចប្រាប់អ្វីដែលអ្នកចង់រក៖ អគារ អាហារ បង្គន់ ឬចំណត។'], ['ដើរតាមខ្សែពណ៌ខៀវ', 'វាចាប់ផ្ដើមពីច្រកចូលរបស់អ្នក ហើយទៅតាមផ្លូវដែលដើរបាន។'], ['រកមើលពណ៌លឿង', 'កន្លែងដែលអ្នកត្រូវទៅ មានពណ៌លឿងតែមួយគត់លើផែនទី។']],
    kind: { campus: 'សាលា', hospital: 'មន្ទីរពេទ្យ', office: 'ការិយាល័យរដ្ឋ', museum: 'សារមន្ទីរ', market: 'ផ្សារ', station: 'ស្ថានីយ', other: 'កន្លែង' }, notyet: 'មិនទាន់មានកន្លែងប្រភេទនេះទេ។', start: 'ច្រកចូល', goal: 'កន្លែងត្រូវទៅ',
    kinds: { campus: 'សាលា', hospital: 'មន្ទីរពេទ្យ', office: 'ការិយាល័យរដ្ឋ', museum: 'សារមន្ទីរ', market: 'ផ្សារ', station: 'ស្ថានីយ', other: 'កន្លែងផ្សេងៗ' },
    things: { building: 'អគារ', food: 'អាហារ', toilet: 'បង្គន់', office: 'ការិយាល័យ', parking: 'ចំណត', sport: 'កីឡា', gate: 'ច្រកចូល' },
    opening: (n) => `កំពុងបើក ${n}`, once: 'ផែនទី 3D ផ្ទុកតែម្ដង រួចប្រើបានរលូន។', failed: 'ផែនទីមិនបានបើកទេ', again: 'ពិនិត្យអ៊ីនធឺណិត រួចសាកម្ដងទៀត។', retry: 'សាកម្ដងទៀត', back: 'ត្រឡប់ទៅកន្លែងទាំងអស់', broken: 'បញ្ជីកន្លែងមិនបានបើកទេ។ ពិនិត្យអ៊ីនធឺណិត រួចបើកទំព័រឡើងវិញ។',
    now: 'ផែនទីបង្ហាញតែខាងក្រៅអគារ។ មិនទាន់មានបន្ទប់ទេ។', town: 'ទីក្រុងក្នុងរូប គ្រាន់តែជាឧទាហរណ៍ មិនមែនជាកន្លែងពិតទេ។', credits: 'ប្រភពផែនទី',
  },
};
