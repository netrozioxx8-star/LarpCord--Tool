"""
larpCord - show "Playing <game>" on your Discord profile without owning the game.

Talks to the Discord desktop app over its local IPC pipe using the game's REAL
Discord application ID, so your profile shows the real game name + icon.
Pure Python standard library - nothing to pip install.
"""

import base64
import json
import os
import struct
import sys
import threading
import time
import uuid
import urllib.request
import tkinter as tk
from tkinter import ttk, messagebox

APP_DIR = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(APP_DIR, "games_cache.json")
DETECTABLE_URL = "https://discord.com/api/v9/applications/detectable"

# headers are 1-tuples; games are (name, real Discord app id, icon hash)
PRESETS = [
    ('🔥 Trending',),
    ('Marvel Rivals', '1314395942253756416', '2dd7882b887306ab5afad03452869ad8'),
    ('Invokers: Titan Legacy', '1547021075949293579', 'c08720de233ed42510d6da271103d682'),
    ('ARKNIGHTS: ENDFIELD', '1461154307171811401', 'a1c43f46f274856e6fb9edc8afda149d'),
    ('ARC Raiders', '1432419613165228174', '7ce8aa26a0dd472740eebeb9c25e6577'),
    ('Battlefield 6', '1425690433018925056', '385864ebfdda22c76c0bd944c8722efd'),
    ('Call of Duty: Black Ops 7', '1423760184819581080', '24baf12668a0a73f2bda524e7a7c1cd9'),
    ('Hytale', '1458530944955973852', 'cad9ef3e76a5c964cd07efe541a7a80a'),
    ('Where Winds Meet', '1437509662303059998', '54b48542501564ce5e9837f7fa3171a5'),
    ('Megabonk', '1418627783365492847', 'bb6dc20755bda9cf4621fef9068f335f'),
    ('Dispatch', '1430601682257051760', '57867cb58e2fcb4fa38019cd70ec9a09'),
    ('Borderlands 4', '1415390815056035891', '223b0d8452cdda930d32664fa711b0f4'),
    ('Hollow Knight: Silksong', '1413176957381771337', 'be0d6b8a18a1e177dafc5d8b0e8fde7e'),
    ('Clair Obscur: Expedition 33', '1364888648839073802', '16d6294a8486c2fcdede9703ee0e737a'),
    ('Grand Theft Auto VI', '1445160676522856458', None),
    ('Marathon', '1451409609632911453', '0789970679c92682465f591ad2587cb7'),
    ('Pokémon Legends: Z-A', '1440131289255510016', '8afb2bc312c9c3667008669e38bc333d'),
    ('Silent Hill f', '1419911217249517568', '5e9c1bbc993f5800e37427705d3d5b77'),
    ('Dying Light: The Beast', '1418280474832277605', 'e0a348a20f659574b4d0c1c77d16b1da'),
    ('Blue Protocol: Star Resonance', '1425830254437601330', 'f031daecc2da8fc3274fd04fd33613df'),
    ('Duet Night Abyss', '1440136452942856234', 'e5d4c39285bdd181f09746fc9f6722c0'),
    ('🧱 Sandbox / chill',),
    ('Minecraft', '1402418491272986635', '166fbad351ecdd02d11a3b464748f66b'),
    ('ROBLOX', '363445589247131668', 'f2b60e350a2097289b3b0b877495e55f'),
    ('Terraria', '1402418344912752671', '4c3c185abc0dfb4cb1ec5612de4d7366'),
    ('Stardew Valley', '359509387670192128', '1e84012079d438b46bbb3c3bf2a409bb'),
    ('Palworld', '1197827812623650866', 'f2039761488809de552d44ebc6739ffe'),
    ('Satisfactory', '1402416959819350078', '7d9c387b1cb5fb7d7efd6d6e4243924c'),
    ('Factorio', '358422126602223616', '7624a1d91d9828ed2f2dc3510bbe09e6'),
    ('Valheim', '1124358970618953818', '93ac3b8489a031b721995a99102c73f1'),
    ('Raft', '449806905901056012', 'aa3b7a0ded0341cfbfd463d349e06add'),
    ('Grounded 2', '1399813841487007976', '3a8b8fc52015a9269ca3c02b280d2d69'),
    ('Supermarket Simulator', '1210255037650182144', '2032d43272f5a2c945a3442e1556bb2b'),
    ("Garry's Mod", '356879032584896512', 'ade1008d735a1a134693b15ce02d79a8'),
    ('Infinity Nikki', '1366625080871878687', '19e463115f1866b115f77f918bd35443'),
    ('Schedule I', '1353866015351636098', '817171e4b4335b12b8a9da2a290e73fb'),
    ('🔫 Shooters',),
    ('VALORANT', '700136079562375258', '11f81959f4fdd76ca6c39c59eac256c1'),
    ('Counter-Strike 2', '1158877933042143272', '558f5a26ecb3b17c3dea3d15c1df537a'),
    ('Fortnite', '1402418703554842694', 'c1864b38910c209afd5bf6423b672022'),
    ('Apex Legends', '542075586886107149', '91fac0600c5b6527c1aea95a93c6a8e0'),
    ('Call of Duty: Black Ops 6', '1306357637893587014', 'ac74b58c929f6d38cba8300c7f632217'),
    ('Call of Duty: Warzone', '1500967742772215959', 'c802c98419b96302ed17d5440b457371'),
    ('Rainbow Six Siege', '356876590342340608', '01125e693db476e6f83f7d9769080fd0'),
    ('THE FINALS', '1182713227491147776', 'b5e88216b2c5f93553c2d53bd859aff9'),
    ('Delta Force', '1314682894106497096', '4bdf24b519467ca45422f7337d093ea1'),
    ('Escape from Tarkov', '406637848297472017', '5157d17951501b45c4bbca41571a19fe'),
    ('Arena Breakout: Infinite', '1238113262969557002', '875d98319a2138f0ccd270027b39d67e'),
    ('Strinova', '1309337599235588226', 'a3c8a6bd347db79232aae3a96faf4338'),
    ('Destiny 2', '372438022647578634', '876323877dd2f3e3fdfc1637a30eb356'),
    ('Ready or Not', '1174041358995042375', 'c23389ea4e5ed305702cbcffc5f12fe2'),
    ('Bodycam', '1248788687370588220', '4a25467ed02eb5f59fb78e54ff7a7f30'),
    ('Team Fortress 2', '356888577310851072', 'f903d1168b9f975761f53b91e1a20b26'),
    ('Battlefield 2042', '1162076274622222346', '7078c9c6c22dd30ed0cc8c4f3cc860f4'),
    ('Deadlock', '1276737795012165766', '08e679bae42c738a66c1b2e0e546ecc0'),
    ('👻 Horror / co-op',),
    ('Escape the Backrooms', '1162085521816813721', '9ef2d892199f7a513c49c9718e5b4e0e'),
    ('Backrooms: Escape Together', '1124354512241573938', '0e37e1692c1a664c58ce619039891967'),
    ('Inside the Backrooms', '1124351718134661200', '4ca2448dddce4ad18bcb928506bb484f'),
    ('The Backrooms Game', '1124351852331413574', 'e70ca65e0f0c0ab82f59736a09e7ccbe'),
    ('R.E.P.O.', '1344368447928401961', '7ca82489f26e61746f10274de3929e47'),
    ('PEAK', '1384276457596911676', '37eee4b1978084ab2c9ea0560173c6f6'),
    ('Lethal Company', '1167674267748540516', '4f1ee29121b9a0f4dfcc4ce6bb9bd5af'),
    ('Content Warning', '1224418065295478955', '70ba8e85259eb8a64e66cb4cedf27b0b'),
    ('Phasmophobia', '1402418103702524046', '5264f0edf1f23be2f7e85b213e24a60e'),
    ('Dead by Daylight', '357607133254254632', '10e00dd3d2a7677eed99edb506d21c15'),
    ('Poppy Playtime', '1208158768211300372', 'a1dd09852f1c52139829146699b78334'),
    ("Five Nights at Freddy's: Security Breach", '1124351836544053340', '83cf9cf772c41ae5166d9321cb782378'),
    ('Chained Together', '1253061774555611238', '175f4a2e3649615553d8085367b3f90f'),
    ('Sons of the Forest', '1080279445153263686', '48269894766fd44d9a144f8f7541cce0'),
    ('7 Days to Die', '363409643973771264', 'bbda03dd7c05264447674d691713b344'),
    ('Left 4 Dead 2', '356954277803065354', '0a542ebb0544c5427f24deb3c67fcc99'),
    ('Split Fiction', '1346539568043655208', '39ec976d7061adb25616a018dfa57eb3'),
    ('⚔️ Gacha / anime',),
    ('Genshin Impact', '762434991303950386', '0a7cc00267310bf4afdd78b175a7aeea'),
    ('Honkai: Star Rail', '1121201675240210523', '444d067889922e42b0af99b13e5d5c72'),
    ('Zenless Zone Zero', '1257819671114289184', 'fb528a20677f93d8f365fac88e3f0713'),
    ('Wuthering Waves', '1247227126416146462', '1e7d7e9ca69ea0951467994c581f70f5'),
    ('Blue Archive', '1390512760860704889', '19ba4ecdee046d613e283e1993e3fdb8'),
    ('Reverse: 1999', '1294374009571643523', 'f01093686a279ea35614378b414d6453'),
    ('Punishing: Gray Raven', '1442737615211069602', '8d345e635ccf96f29b9bc76fe00787f6'),
    ('Snowbreak: Containment Zone', '1191652130323431514', 'c7d1ad0fe5645219fa83dc3c0332dd0d'),
    ("GIRLS' FRONTLINE 2: EXILIUM", '1339098696419246110', '5a35b7e32cb3a5854198b537026e226b'),
    ('Tower of Fantasy', '1355934660961501254', '0acdfd57b5866ff2a7991c00f08a5781'),
    ('Limbus Company', '1124352399570653185', 'fa97e03a89172d50f93821b1bf880863'),
    ('🗡️ RPG / action',),
    ('ELDEN RING', '1402418436809953330', '28c674e1de18e7a100a44559d64a55b8'),
    ('ELDEN RING NIGHTREIGN', '1377783621775130694', 'be5767e5d6fc2f9ab982f461cff7a528'),
    ('Monster Hunter Wilds', '1344912009807794256', '46eae650a867fe41576517b08f74fa73'),
    ('Black Myth: Wukong', '1272842103910699040', '908f3f31004652e1971c6e8a4b9d7c30'),
    ('Path of Exile 2', '1328876348361412619', '92f9a5cdd07512bd7131b76f0dc21fd3'),
    ('Cyberpunk 2077', '787443973538971748', '023b9ec72cd60e31e25bca878c77984a'),
    ('Red Dead Redemption 2', '1402418648332898466', '86479a5f873535f5b432c738a0bb400c'),
    ('Lies of P', '1153677203305930762', '5c7eccd15b8eab45594d29948c48cca8'),
    ('Hades II', '1237101681695522867', 'e8aaa81a90f8c36e88014722906884b6'),
    ('Warframe', '1402418586244612216', 'ec8b67da7dc043bc20ab5de1653a306a'),
    ('Once Human', '1260340082150346932', 'ec8a566bcaad1d21e45e728e1307ab1a'),
    ('Dune: Awakening', '1342435759440924712', '09d654b65583ab53a6126712872e01f5'),
    ('HELLDIVERS 2', '1205090671527071784', '6d49be66d5f2b88bdfc8cc7095abdbda'),
    ('Mecha BREAK', '1233779715521777838', 'bf8c369fb8b44238b9656a44e309131e'),
    ('Rust', '1402418594532298837', '9ab7e18473429b016307b867e6c924a4'),
    ('🏆 Competitive / party',),
    ('League of Legends', '1402418696126992445', '7c99428541032ac02ec6981d88b78fb7'),
    ('Dota 2', '356875988589740042', '6b4b3fa4c83555d3008de69d33a60588'),
    ('Rocket League', '356877880938070016', 'a74899a5190c48a3e6ce9f8d2eaff348'),
    ('REMATCH', '1384231110787072130', 'cb30f099f6873b54480478ccb127c643'),
    ('EA Sports FC 26', '1421154726023532544', 'e9cd3aff85473f6d4e19ba9bf1b443f7'),
    ('NBA 2K26', '1411078068629536828', 'fd654b788344e34072e37858c364ee28'),
    ('Brawlhalla', '356944273133928458', '635721ef4940b790623761863e13afb0'),
    ('Rivals of Aether II', '1298888754882150441', '45fd580f3fcc6680b8dc710001bb2100'),
    ('Mobile Legends: Bang Bang', '1441992389232165056', None),
    ('Clash Royale', '1420796862369239162', 'f05da0166e18fb43448c33dfac7a6f8b'),
    ('Among Us', '1402418440685486130', 'e6cf30ebdaf6e657f636f391b29f06f8'),
    ('Goose Goose Duck', '1067554911358832721', '9f8b7b0ab32c432179ec6798166a8c8b'),
    ('Fall Guys', '742897755160313986', '87695409002d97fbd5ce7cba1796f2e8'),
    ('Pummel Party', '1440142747397914695', 'c7c3e0fe7aae45cb0c997b38e069913c'),
    ('Bopl Battle', '1174921876041125928', '6c95be83f196f656ed72b50f44537f28'),
    ('🎵 Indie / rage',),
    ('osu!', '1402418239342120960', 'ea86f6c52576847a7cb81f1c1faa18a3'),
    ('Geometry Dash', '356942674672091136', '67f35d9429ee338d6f2824163c1b773d'),
    ('Getting Over It with Bennett Foddy', '389968138688659466', 'f61d2ad31d598449d3cb9aaaa4035f2c'),
    ('Only Up!', '1289270391524556921', 'ecdcd7087af1dc88cd8b0d6a9cbd6da1'),
    ('Gorilla Tag', '1124351721745956864', 'cf07b53c490e65dfe91a6dd682354119'),
    ('Bloons TD 6', '1402418571715543120', 'a0a565c547795c027b82f58c4a391c43'),
    ('deltarune', '1379852275454836837', 'ea4f2d86c103b7adea7656c1dd28c95d'),
    ('UNDERTALE', '363409849859571722', '99ec17659fe44ba31ab007b85fd2454c'),
    ('Blue Prince', '1360056802011648111', 'b5718259c00d06f9c68dcfefa0520763'),
    ('Portal 2', '359508941782122496', '80c416fd6e0d3104e5eab72f9077d72d'),
]


# ======================= Discord IPC (no pypresence) =======================
class DiscordError(Exception):
    pass


# ---- debug log (shown by the Debug button) ----
import queue
LOG = queue.Queue()
OPS = {0: "HANDSHAKE", 1: "FRAME", 2: "CLOSE", 3: "PING", 4: "PONG"}


def log(msg):
    LOG.put(time.strftime("%H:%M:%S ") + msg)


def _ipc_paths():
    if sys.platform == "win32":
        return [rf"\\?\pipe\discord-ipc-{i}" for i in range(10)]
    bases = [os.environ.get(k) for k in ("XDG_RUNTIME_DIR", "TMPDIR", "TMP", "TEMP")]
    bases = [b for b in bases if b] + ["/tmp", f"/run/user/{os.getuid()}"]
    subs = ["", "app/com.discordapp.Discord", "app/com.discordapp.DiscordCanary",
            "snap.discord", "snap.discord-canary", ".flatpak/dev.vencord.Vesktop/xdg-run"]
    out = []
    for b in dict.fromkeys(bases):
        for s in subs:
            for i in range(10):
                out.append(os.path.join(b, s, f"discord-ipc-{i}"))
    return out


class DiscordIPC:
    """Minimal blocking Discord RPC client."""

    def __init__(self, client_id):
        self.client_id = str(client_id)
        self.f = None      # windows pipe file
        self.sock = None   # unix socket

    # -- low level --
    def _write(self, data):
        if self.f:
            self.f.write(data)
            self.f.flush()
        else:
            self.sock.sendall(data)

    def _read(self, n):
        buf = b""
        while len(buf) < n:
            chunk = self.f.read(n - len(buf)) if self.f else self.sock.recv(n - len(buf))
            if not chunk:
                raise DiscordError("Discord closed the connection")
            buf += chunk
        return buf

    def _send(self, op, payload):
        body = json.dumps(payload).encode("utf-8")
        log(f">> {OPS.get(op, op)} {json.dumps(payload, ensure_ascii=False)}")
        self._write(struct.pack("<II", op, len(body)) + body)

    def _recv(self):
        op, length = struct.unpack("<II", self._read(8))
        data = json.loads(self._read(length).decode("utf-8")) if length else {}
        log(f"<< {OPS.get(op, op)} {json.dumps(data, ensure_ascii=False)[:600]}")
        if op == 2:  # CLOSE
            raise DiscordError(f"Discord refused: {data.get('message', data)}")
        return data

    # -- api --
    def connect(self):
        denied = False
        for path in _ipc_paths():
            try:
                if sys.platform == "win32":
                    self.f = open(path, "r+b", buffering=0)
                else:
                    if not os.path.exists(path):
                        continue
                    import socket
                    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                    s.connect(path)
                    self.sock = s
                log(f"pipe found: {path}")
                break
            except PermissionError:
                denied = True
            except OSError:
                continue
        else:
            if denied:
                raise DiscordError("Discord is running as admin. Run larpCord as admin too, or restart Discord normally.")
            log("no Discord pipe found (tried discord-ipc-0..9)")
            raise DiscordError("Discord desktop app not found. Open Discord (not the browser one) and try again.")

        self._send(0, {"v": 1, "client_id": self.client_id})
        ready = self._recv()
        if ready.get("evt") != "READY":
            raise DiscordError(f"Handshake failed: {ready}")
        user = ready.get("data", {}).get("user", {})
        return user.get("global_name") or user.get("username") or "you"

    def set_activity(self, activity):
        self._send(1, {"cmd": "SET_ACTIVITY", "nonce": str(uuid.uuid4()),
                       "args": {"pid": os.getpid(), "activity": activity}})
        res = self._recv()
        if res.get("evt") == "ERROR":
            raise DiscordError(res.get("data", {}).get("message", "SET_ACTIVITY failed"))

    def close(self):
        try:
            self.set_activity(None)
            self._send(2, {})
        except Exception:
            pass
        for h in (self.f, self.sock):
            try:
                if h:
                    h.close()
            except Exception:
                pass
        self.f = self.sock = None


# ======================= game database =======================
def load_games(force=False):
    """Discord's full detectable games list (~25k). Cached for 3 days."""
    if not force and os.path.exists(CACHE) and time.time() - os.path.getmtime(CACHE) < 3 * 86400:
        with open(CACHE, encoding="utf-8") as f:
            return json.load(f)
    req = urllib.request.Request(DETECTABLE_URL, headers={"User-Agent": "Mozilla/5.0 larpCord"})
    with urllib.request.urlopen(req, timeout=20) as r:
        raw = json.loads(r.read().decode("utf-8"))
    games = [{"id": g["id"], "name": g["name"], "icon": g.get("icon_hash"),
              "aliases": g.get("aliases") or []} for g in raw]
    with open(CACHE, "w", encoding="utf-8") as f:
        json.dump(games, f)
    return games


def icon_url(app_id, icon_hash):
    return f"https://cdn.discordapp.com/app-icons/{app_id}/{icon_hash}.png?size=512" if icon_hash else None


# ======================= presence runner =======================
class Larper:
    def __init__(self):
        self.thread = None
        self.stop_evt = threading.Event()
        self.lock = threading.Lock()
        self.activity = None
        self.dirty = threading.Event()

    def start(self, app_id, activity, on_ok, on_error):
        self.stop()
        self.stop_evt.clear()
        self.activity = activity

        def run():
            ipc = DiscordIPC(app_id)
            try:
                who = ipc.connect()
                on_ok(who)
                while not self.stop_evt.is_set():
                    with self.lock:
                        act = dict(self.activity)
                    ipc.set_activity(act)
                    self.dirty.clear()
                    # refresh every 15s, or sooner when user hits Update
                    for _ in range(150):
                        if self.stop_evt.is_set() or self.dirty.is_set():
                            break
                        time.sleep(0.1)
            except Exception as e:
                log(f"ERROR {e}")
                on_error(str(e))
            finally:
                ipc.close()
                log("disconnected")

        self.thread = threading.Thread(target=run, daemon=True)
        self.thread.start()

    def update(self, activity):
        with self.lock:
            self.activity = activity
        self.dirty.set()

    def running(self):
        return bool(self.thread and self.thread.is_alive())

    def stop(self):
        self.stop_evt.set()
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=5)
        self.thread = None


# ======================= GUI =======================
C = dict(
    rail="#1e1f22", side="#2b2d31", main="#313338", card="#2b2d31", input="#1e1f22",
    hover="#35373c", sel="#404249", text="#f2f3f5", body="#dbdee1", sub="#b5bac1", muted="#949ba4",
    blurple="#5865f2", blurple_h="#4752c4", green="#248046", green_h="#1a6334", on="#23a559",
    red="#da373c", red_h="#a12828", grey="#4e5058", grey_h="#6d6f78",
)
FONT = "Segoe UI"


def rrect(cv, x1, y1, x2, y2, r, **kw):
    pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2, x2 - r, y2,
           x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
    return cv.create_polygon(pts, smooth=True, **kw)


class Btn(tk.Label):
    def __init__(self, parent, text, cmd, bg, hov, w=12):
        super().__init__(parent, text=text, bg=bg, fg="white", font=(FONT, 10, "bold"), cursor="hand2",
                         padx=14, pady=8, width=w)
        self._bg, self._hov = bg, hov
        self.bind("<Button-1>", lambda e: cmd())
        self.bind("<Enter>", lambda e: self.config(bg=self._hov))
        self.bind("<Leave>", lambda e: self.config(bg=self._bg))


class Toggle(tk.Canvas):
    def __init__(self, parent, var, bg):
        super().__init__(parent, width=42, height=24, bg=bg, highlightthickness=0, cursor="hand2")
        self.var = var
        self.bind("<Button-1>", lambda e: (self.var.set(not self.var.get()), self.draw()))
        self.draw()

    def draw(self):
        self.delete("all")
        on = self.var.get()
        rrect(self, 1, 3, 41, 21, 9, fill=C["on"] if on else "#80848e")
        x = 29 if on else 13
        self.create_oval(x - 8, 4, x + 8, 20, fill="white", outline="")


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("larpCord")
        self.geometry("940x640")
        self.minsize(880, 600)
        self.configure(bg=C["main"])
        self.larper = Larper()
        self.games, self.shown = [], []
        self.selected, self.sel_idx = None, None
        self.started_at = None
        self.icons = {}     # app_id -> PhotoImage
        self.ph_on = True

        st = ttk.Style(self)
        st.theme_use("clam")
        st.configure("Vertical.TScrollbar", background="#1a1b1e", troughcolor=C["side"], bordercolor=C["side"],
                     arrowcolor=C["side"], lightcolor="#1a1b1e", darkcolor="#1a1b1e", relief="flat")
        st.map("Vertical.TScrollbar", background=[("active", "#111214")])

        self._build()
        self._show_presets()
        self._tick()
        threading.Thread(target=self._load_db, daemon=True).start()
        self.protocol("WM_DELETE_WINDOW", self._quit)

    # ---------- widgets ----------
    def _entry(self, parent, var, width=None):
        e = tk.Entry(parent, textvariable=var, bg=C["input"], fg=C["body"], insertbackground=C["text"],
                     relief="flat", font=(FONT, 11), highlightthickness=0, bd=0)
        if width:
            e.config(width=width)
        return e

    def _label(self, parent, text, bg=None):
        return tk.Label(parent, text=text.upper(), bg=bg or C["main"], fg=C["sub"], font=(FONT, 8, "bold"))

    def _build(self):
        # ----- sidebar -----
        side = tk.Frame(self, bg=C["side"], width=290)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)

        top = tk.Frame(side, bg=C["side"], height=56)
        top.pack(fill="x")
        top.pack_propagate(False)
        tk.Label(top, text=".", bg=C["side"], font=(FONT, 16)).pack(side="left", padx=(16, 6))
        tk.Label(top, text="larpCord-Tool", bg=C["side"], fg=C["text"], font=(FONT, 14, "bold")).pack(side="left")
        tk.Frame(side, bg="#1f2023", height=1).pack(fill="x")

        sb = tk.Frame(side, bg=C["side"])
        sb.pack(fill="x", padx=10, pady=10)
        box = tk.Frame(sb, bg=C["input"])
        box.pack(fill="x")
        tk.Label(box, text="🔍", bg=C["input"], fg=C["muted"], font=(FONT, 9)).pack(side="left", padx=(8, 0))
        self.q = tk.StringVar()
        self.search = tk.Entry(box, textvariable=self.q, bg=C["input"], fg=C["muted"], insertbackground=C["text"],
                               relief="flat", font=(FONT, 10), highlightthickness=0, bd=0)
        self.search.pack(side="left", fill="x", expand=True, ipady=7, padx=6)
        self.search.insert(0, "Find a game")
        self.search.bind("<FocusIn>", self._ph_in)
        self.search.bind("<FocusOut>", self._ph_out)
        self.q.trace_add("write", lambda *_: self._search())

        lf = tk.Frame(side, bg=C["side"])
        lf.pack(fill="both", expand=True, padx=(8, 0), pady=(0, 4))
        sc = ttk.Scrollbar(lf, orient="vertical")
        sc.pack(side="right", fill="y")
        self.lb = tk.Listbox(lf, bg=C["side"], fg=C["sub"], selectbackground=C["sel"], selectforeground=C["text"],
                             relief="flat", bd=0, font=(FONT, 11), activestyle="none", highlightthickness=0,
                             yscrollcommand=sc.set, exportselection=False)
        self.lb.pack(side="left", fill="both", expand=True)
        sc.config(command=self.lb.yview)
        self.lb.bind("<<ListboxSelect>>", self._pick)

        self.db_lbl = tk.Label(side, text="loading game list…", bg="#232428", fg=C["muted"], font=(FONT, 9),
                               anchor="w", padx=14, pady=10)
        self.db_lbl.pack(fill="x")

        # ----- main -----
        main = tk.Frame(self, bg=C["main"])
        main.pack(side="left", fill="both", expand=True)

        bar = tk.Frame(main, bg=C["main"], height=56)
        bar.pack(fill="x", padx=32)
        bar.pack_propagate(False)
        self.game_lbl = tk.Label(bar, text="Pick a game", bg=C["main"], fg=C["text"], font=(FONT, 16, "bold"))
        self.game_lbl.pack(side="left")
        self.id_lbl = tk.Label(bar, text="", bg=C["main"], fg=C["muted"], font=(FONT, 9))
        self.id_lbl.pack(side="left", padx=10, pady=(6, 0))
        tk.Frame(main, bg="#26272b", height=1).pack(fill="x")

        body = tk.Frame(main, bg=C["main"])
        body.pack(fill="both", expand=True, padx=32, pady=(18, 0))

        self._label(body, "Preview").pack(anchor="w")
        self.card = tk.Canvas(body, height=150, bg=C["main"], highlightthickness=0)
        self.card.pack(fill="x", pady=(6, 18))
        self.card.bind("<Configure>", lambda e: self._draw_card())

        self.line1, self.line2 = tk.StringVar(), tk.StringVar()
        self.party_cur, self.party_max = tk.StringVar(), tk.StringVar()
        self.hours = tk.StringVar(value="0")
        self.show_time = tk.BooleanVar(value=True)
        for v in (self.line1, self.line2, self.party_cur, self.party_max, self.hours):
            v.trace_add("write", lambda *_: self._draw_card())
        self.show_time.trace_add("write", lambda *_: self._draw_card())

        row = tk.Frame(body, bg=C["main"])
        row.pack(fill="x")
        for i, (lbl, var) in enumerate((("Line 1 (optional)", self.line1), ("Line 2 (optional)", self.line2))):
            col = tk.Frame(row, bg=C["main"])
            col.pack(side="left", fill="x", expand=True, padx=(0, 12 if i == 0 else 0))
            self._label(col, lbl).pack(anchor="w")
            self._entry(col, var).pack(fill="x", ipady=8, pady=(6, 0))

        row2 = tk.Frame(body, bg=C["main"])
        row2.pack(fill="x", pady=(16, 0))
        c1 = tk.Frame(row2, bg=C["main"])
        c1.pack(side="left")
        self._label(c1, "Party size (optional)").pack(anchor="w")
        pf = tk.Frame(c1, bg=C["main"])
        pf.pack(anchor="w", pady=(6, 0))
        self._entry(pf, self.party_cur, 5).pack(side="left", ipady=8)
        tk.Label(pf, text=" of ", bg=C["main"], fg=C["sub"], font=(FONT, 10)).pack(side="left")
        self._entry(pf, self.party_max, 5).pack(side="left", ipady=8)
        c2 = tk.Frame(row2, bg=C["main"])
        c2.pack(side="left", padx=40)
        self._label(c2, "Timer starts at (hours)").pack(anchor="w")
        self._entry(c2, self.hours, 8).pack(anchor="w", ipady=8, pady=(6, 0))
        c3 = tk.Frame(row2, bg=C["main"])
        c3.pack(side="left")
        self._label(c3, "Show elapsed time").pack(anchor="w")
        Toggle(c3, self.show_time, C["main"]).pack(anchor="w", pady=(8, 0))

        bf = tk.Frame(body, bg=C["main"])
        bf.pack(fill="x", pady=(26, 0))
        Btn(bf, "Start larping", self._start, C["green"], C["green_h"], 14).pack(side="left")
        Btn(bf, "Update", self._update, C["blurple"], C["blurple_h"], 8).pack(side="left", padx=8)
        Btn(bf, "Stop", self._stop, C["red"], C["red_h"], 8).pack(side="left")
        Btn(bf, "Debug log", self._debug, C["grey"], C["grey_h"], 10).pack(side="right")

        # status bar
        sbar = tk.Frame(main, bg="#2b2d31")
        sbar.pack(side="bottom", fill="x")
        self.dot = tk.Canvas(sbar, width=12, height=12, bg="#2b2d31", highlightthickness=0)
        self.dot.pack(side="left", padx=(16, 6), pady=12)
        self.dot_id = self.dot.create_oval(1, 1, 11, 11, fill=C["muted"], outline="")
        self.status = tk.Label(sbar, text="Not connected", bg="#2b2d31", fg=C["sub"], font=(FONT, 10), anchor="w")
        self.status.pack(side="left", fill="x", expand=True)

    # ---------- placeholder ----------
    def _ph_in(self, _):
        if self.ph_on:
            self.search.delete(0, "end")
            self.search.config(fg=C["body"])
            self.ph_on = False

    def _ph_out(self, _):
        if not self.q.get():
            self.ph_on = True
            self.search.insert(0, "Find a game")
            self.search.config(fg=C["muted"])

    # ---------- status ----------
    def _set_status(self, text, color):
        self.status.config(text=text)
        self.dot.itemconfig(self.dot_id, fill=color)

    # ---------- preview card ----------
    def _elapsed(self):
        if not self.show_time.get():
            return None
        if self.larper.running() and self.started_at:
            s = int(time.time() - self.started_at)
        else:
            try:
                s = int(float(self.hours.get() or 0) * 3600)
            except ValueError:
                s = 0
        h, rem = divmod(max(s, 0), 3600)
        m, sec = divmod(rem, 60)
        return (f"{h}:{m:02d}:{sec:02d}" if h else f"{m:02d}:{sec:02d}") + " elapsed"

    def _draw_card(self):
        c = self.card
        c.delete("all")
        w = max(c.winfo_width(), 300)
        rrect(c, 1, 1, w - 1, 149, 12, fill="#232428", outline="")
        if not self.selected:
            c.create_text(w // 2, 75, text="Pick a game from the list", fill=C["muted"], font=(FONT, 11))
            return
        c.create_text(20, 24, text="Playing a game", fill=C["text"], font=(FONT, 10, "bold"), anchor="w")
        img = self.icons.get(self.selected["id"])
        if img:
            c.create_image(20, 46, image=img, anchor="nw")
        else:
            rrect(c, 20, 46, 88, 114, 10, fill=C["blurple"], outline="")
            c.create_text(54, 80, text=self.selected["name"][:1].upper(), fill="white", font=(FONT, 24, "bold"))
        x, tw = 106, w - 126
        y = 54
        c.create_text(x, y, text=self.selected["name"], fill=C["text"], font=(FONT, 11, "bold"), anchor="w", width=tw)
        for t in (self.line1.get().strip(), self.line2.get().strip()):
            if t:
                y += 19
                c.create_text(x, y, text=t, fill=C["body"], font=(FONT, 10), anchor="w", width=tw)
        try:
            cur, mx = int(self.party_cur.get()), int(self.party_max.get())
            if 0 < cur <= mx:
                y += 19
                c.create_text(x, y, text=f"Party  ({cur} of {mx})", fill=C["body"], font=(FONT, 10), anchor="w")
        except ValueError:
            pass
        el = self._elapsed()
        if el:
            y += 19
            c.create_text(x, y, text=el, fill=C["on"], font=(FONT, 10), anchor="w")

    def _tick(self):
        self._draw_card()
        self.after(1000, self._tick)

    # ---------- data ----------
    def _load_db(self):
        try:
            self.games = load_games()
            msg = f"{len(self.games):,} Discord games available"
        except Exception as e:
            msg = f"Offline - presets only ({e.__class__.__name__})"
        self.after(0, lambda: self.db_lbl.config(text=msg))

    def _show_presets(self):
        self.shown = [{"header": p[0]} if len(p) == 1 else {"id": p[1], "name": p[0], "icon": p[2]} for p in PRESETS]
        self._fill()

    def _search(self):
        if self.ph_on:
            return
        q = self.q.get().strip().lower()
        if not q:
            return self._show_presets()
        if not self.games:
            self.shown = [{"id": p[1], "name": p[0], "icon": p[2]} for p in PRESETS
                          if len(p) == 3 and q in p[0].lower()]
        else:
            exact, starts, contains = [], [], []
            for g in self.games:
                names = [g["name"].lower()] + [a.lower() for a in g["aliases"]]
                if q in names:
                    exact.append(g)
                elif any(n.startswith(q) for n in names):
                    starts.append(g)
                elif any(q in n for n in names):
                    contains.append(g)
            self.shown = (exact + starts + contains)[:200]
        self._fill()

    def _fill(self):
        self.lb.delete(0, "end")
        for g in self.shown:
            if "header" in g:
                self.lb.insert("end", "  " + g["header"].upper())
                self.lb.itemconfig("end", fg=C["muted"], selectbackground=C["side"], selectforeground=C["muted"])
            else:
                self.lb.insert("end", "      " + g["name"])

    def _pick(self, _=None):
        sel = self.lb.curselection()
        if not sel:
            return
        g = dict(self.shown[sel[0]])
        if "header" in g:
            self.lb.selection_clear(0, "end")
            if self.sel_idx is not None:
                self.lb.selection_set(self.sel_idx)
            return
        self.sel_idx = sel[0]
        if not g.get("icon") and self.games:
            m = next((x for x in self.games if x["id"] == g["id"]), None)
            if m:
                g["icon"] = m["icon"]
        self.selected = g
        self.game_lbl.config(text=g["name"])
        self.id_lbl.config(text=f"app id {g['id']}")
        self._draw_card()
        if g["id"] not in self.icons and g.get("icon"):
            threading.Thread(target=self._fetch_icon, args=(g,), daemon=True).start()

    def _fetch_icon(self, g):
        try:
            url = f"https://cdn.discordapp.com/app-icons/{g['id']}/{g['icon']}.png?size=64"
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 larpCord"})
            data = base64.b64encode(urllib.request.urlopen(req, timeout=10).read())
            self.after(0, lambda: self._set_icon(g["id"], data))
        except Exception:
            pass

    def _set_icon(self, app_id, data):
        try:
            self.icons[app_id] = tk.PhotoImage(data=data)
            self._draw_card()
        except tk.TclError:
            pass

    # ---------- presence ----------
    def _activity(self):
        a = {"type": 0}  # 0 = "Playing"
        if self.line1.get().strip():
            a["details"] = self.line1.get().strip()[:128]
        if self.line2.get().strip():
            a["state"] = self.line2.get().strip()[:128]
        url = icon_url(self.selected["id"], self.selected.get("icon"))
        if url:
            a["assets"] = {"large_image": url, "large_text": self.selected["name"]}
        if self.show_time.get():
            a["timestamps"] = {"start": self.started_at}
        try:
            cur, mx = int(self.party_cur.get()), int(self.party_max.get())
            if 0 < cur <= mx:
                a["party"] = {"id": "larp", "size": [cur, mx]}
        except ValueError:
            pass
        return a

    def _start(self):
        if not self.selected:
            return messagebox.showinfo("larpCord", "Pick a game first")
        try:
            hrs = float(self.hours.get() or 0)
        except ValueError:
            hrs = 0
        self.started_at = int(time.time() - hrs * 3600)
        self._set_status("Connecting to Discord…", "#f0b232")
        self.larper.start(self.selected["id"], self._activity(), self._ok, self._err)

    def _update(self):
        if not self.larper.running():
            return self._start()
        self.larper.update(self._activity())
        self._set_status(f"Updated - larping {self.selected['name']}", C["on"])

    def _stop(self):
        self.larper.stop()
        self._set_status("Stopped", C["muted"])

    def _ok(self, who):
        name = self.selected["name"]
        self.after(0, lambda: self._set_status(f"Connected as {who} - larping {name}", C["on"]))

    def _err(self, msg):
        self.after(0, lambda: self._set_status(msg, C["red"]))

    # ---------- debug ----------
    def _debug(self):
        """Live log of everything sent to / received from Discord."""
        if getattr(self, "dbg", None) and self.dbg.winfo_exists():
            return self.dbg.lift()
        self.dbg = tk.Toplevel(self)
        self.dbg.title("larpCord - debug log")
        self.dbg.geometry("820x380")
        self.dbg.configure(bg=C["main"])
        txt = tk.Text(self.dbg, bg="#111214", fg=C["sub"], insertbackground=C["text"], relief="flat",
                      font=("Consolas", 9), wrap="word", bd=0, padx=10, pady=8)
        txt.pack(fill="both", expand=True, padx=10, pady=10)
        txt.insert("end", f"larpCord debug | python {sys.version.split()[0]} | {sys.platform}\n"
                          f"pipes checked: {_ipc_paths()[0]} ... (10)\n\n")
        for tag, col in (("out", "#8ea1e1"), ("in", "#57f287"), ("err", "#ed4245")):
            txt.tag_config(tag, foreground=col)

        def pump():
            if not self.dbg.winfo_exists():
                return
            while not LOG.empty():
                line = LOG.get()
                tag = "err" if "ERROR" in line or "no Discord" in line else "out" if " >> " in line else "in" if " << " in line else None
                txt.insert("end", line + "\n", tag)
                txt.see("end")
            self.dbg.after(200, pump)
        pump()

    def _quit(self):
        self.larper.stop()
        self.destroy()


if __name__ == "__main__":
    App().mainloop()
  #If you see this well why tf are you looking at the code i aint hiding nothing
