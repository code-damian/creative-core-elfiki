const anchor = ['#zdjecia', '#podejscie'].includes(location.hash) ? location.hash : '#o-nas';
location.replace('/elfiki/' + (location.search || '') + anchor);
