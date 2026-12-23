"""La page charge le script et le style de sa propre version, même derrière un cache qui garde les anciens."""
import re

from linky_tic import __version__

from .test_acces import essai


def test_adresses_propres_a_la_version(tmp_path):
    async def scenario(c):
        page = await (await c.get("/")).text()
        liens = re.findall(r'(?:href|src)="([^"#:]+\.(?:css|js)[^"]*)"', page)
        assert liens == [f"style.css?v={__version__}", f"app.js?v={__version__}"]
        for lien in liens:
            r = await c.get("/" + lien)
            assert r.status == 200 and len(await r.read()) > 1000

    essai(tmp_path, scenario)
