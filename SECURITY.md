# Biztonsági hiba bejelentése

Ha biztonsági hibát találsz az Alfrédban (például jóváhagyás nélkül futó külső vagy pusztító műveletet,
promptinjekciót, adatszivárgást vagy a homokozó megkerülését), **ne nyilvános issue-ban írd le a részleteket.**

- Használd a GitHub **„Report a vulnerability”** gombját a repó **Security** fülén. Ha ez nincs bekapcsolva, nyiss egy
  rövid issue-t részletek nélkül („biztonsági hiba, kérek elérhetőséget”).
- Írd le, melyik verzióban jelentkezik a hiba (`win-X.XX`), hogyan lehet előidézni, és mi a hatása.

## Amit a projekt garantál, és tesztekkel ellenőriz

- Törlés, küldés és külső művelet csak kifejezett jóváhagyással történhet. Hangból és Telegramról pusztító művelet soha nem indul.
- Pénzügyi adat soha nem megy külső AI-hoz vagy Telegramra.
- Idegen tartalmat (levél, web, dokumentum) olvasó modellhívásnak nincs eszköze.
- Olvasás módban minden új, nem olvasó végpont `409`-et ad.
- A repóban nincs személyes adat, adatbázis, token, jelszó vagy PIN. A titokkereső minden feltöltéskor fut
  (`python -m alfred.secretscan ..`).

A részletes jogosultság-mátrix: [docs/PERMISSIONS.md](docs/PERMISSIONS.md).
