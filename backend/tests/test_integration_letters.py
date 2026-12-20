from app import integration_api
from tests.test_integration_api import INGRESS, PREFIX, SCHOOL, FakeService, _app, _auth, _store
from tests.test_integration_api import _no_supervisor

__all__ = ["_no_supervisor"]

LETTER_KEY = "letter-uuid:recipient-uuid"


class LetterService(FakeService):
    def __init__(self, store, detail=None, outcome=None, fail=False):
        super().__init__(store)
        self.detail = detail
        self.outcome = outcome
        self.fail = fail
        self.read = []
        self.confirmed = []

    def letter_detail(self, connection_id, letter_id, recipient_id):
        self.read.append((connection_id, letter_id, recipient_id))
        if self.fail:
            raise RuntimeError("iserv down")
        return self.detail

    def confirm_letter(self, connection_id, letter_id, recipient_id, text=None, choices=None):
        self.confirmed.append((connection_id, letter_id, recipient_id, text, choices))
        if self.fail:
            raise RuntimeError("iserv down")
        return self.outcome


DETAIL = {
    "title": "Wandertag",
    "body_html": "<p>Liebe Eltern,</p><p>am <b>Freitag</b> ist Wandertag.&nbsp;Bitte</p><ul><li>Brotdose</li><li>5 &euro;</li></ul>",
    "attachments": [{"filename": "Plan.pdf", "url": "/x"}],
    "confirmation": {"type": "read", "open": True, "done": False, "sendable": True},
}


def test_the_letter_route_answers_plain_text_and_the_confirmation_state(tmp_path):
    store = _store(tmp_path)
    service = LetterService(store, detail=DETAIL)
    client, _, _ = _app(tmp_path, store=store, service=service)

    response = client.get(f"{PREFIX}/letter", params={"school": SCHOOL, "id": LETTER_KEY}, headers=_auth(store))

    assert response.status_code == 200
    body = response.json()
    assert body["title"] == "Wandertag"
    assert body["text"] == "Liebe Eltern,\nam Freitag ist Wandertag. Bitte\n- Brotdose\n- 5 €"
    assert body["attachments"] == ["Plan.pdf"]
    assert body["confirmation"] == {"required": True, "done": False, "type": "read", "needs_choice": False}
    assert service.read == [(SCHOOL, "letter-uuid", "recipient-uuid")]


def test_a_letter_without_a_confirmation_needs_none(tmp_path):
    store = _store(tmp_path)
    service = LetterService(store, detail={"title": "Info", "body_html": "Text", "confirmation": None})
    client, _, _ = _app(tmp_path, store=store, service=service)

    body = client.get(f"{PREFIX}/letter", params={"school": SCHOOL, "id": LETTER_KEY}, headers=_auth(store)).json()

    assert body["confirmation"]["required"] is False
    assert body["attachments"] == []


def test_the_letter_routes_need_the_token(tmp_path):
    client, _, _ = _app(tmp_path)

    assert client.get(f"{PREFIX}/letter", params={"school": SCHOOL, "id": LETTER_KEY}).status_code == 401
    assert client.post(f"{PREFIX}/letter/confirm", json={"school": SCHOOL, "id": LETTER_KEY}).status_code == 401


def test_the_letter_routes_refuse_the_ingress_proxy(tmp_path):
    store = _store(tmp_path)
    client, _, _ = _app(tmp_path, store=store, service=LetterService(store, detail=DETAIL))

    response = client.get(
        f"{PREFIX}/letter", params={"school": SCHOOL, "id": LETTER_KEY}, headers={**_auth(store), **INGRESS}
    )

    assert response.status_code == 403


def test_an_unknown_school_or_a_bad_letter_id_is_refused(tmp_path):
    store = _store(tmp_path)
    service = LetterService(store, detail=DETAIL)
    client, _, _ = _app(tmp_path, store=store, service=service)

    unknown = client.get(f"{PREFIX}/letter", params={"school": "nope", "id": LETTER_KEY}, headers=_auth(store))
    bad = client.get(f"{PREFIX}/letter", params={"school": SCHOOL, "id": "only-one-part"}, headers=_auth(store))

    assert unknown.status_code == 404
    assert bad.status_code == 400
    assert bad.json()["error"] == integration_api.ERROR_BAD_LETTER
    assert service.read == []


def test_a_failing_iserv_answers_502(tmp_path):
    store = _store(tmp_path)
    client, _, _ = _app(tmp_path, store=store, service=LetterService(store, fail=True))

    response = client.get(f"{PREFIX}/letter", params={"school": SCHOOL, "id": LETTER_KEY}, headers=_auth(store))

    assert response.status_code == 502
    assert response.json()["error"] == integration_api.ERROR_LETTER_FAILED


def test_the_confirm_route_sends_a_plain_read_confirmation(tmp_path):
    store = _store(tmp_path)
    service = LetterService(store, outcome={"ok": True, "message_key": "api.letters.confirm.ok", "message": "Bestätigt"})
    client, _, _ = _app(tmp_path, store=store, service=service)

    response = client.post(f"{PREFIX}/letter/confirm", json={"school": SCHOOL, "id": LETTER_KEY}, headers=_auth(store))

    assert response.status_code == 200
    assert response.json()["ok"] is True
    assert service.confirmed == [(SCHOOL, "letter-uuid", "recipient-uuid", None, None)]


def test_the_confirm_route_passes_a_refusal_on(tmp_path):
    store = _store(tmp_path)
    service = LetterService(store, outcome={"ok": False, "message_key": "api.letters.confirm.noChoice", "message": "x"})
    client, _, _ = _app(tmp_path, store=store, service=service)

    response = client.post(f"{PREFIX}/letter/confirm", json={"school": SCHOOL, "id": LETTER_KEY}, headers=_auth(store))

    assert response.status_code == 200
    assert response.json()["ok"] is False


def test_the_confirm_route_refuses_a_bad_body(tmp_path):
    store = _store(tmp_path)
    service = LetterService(store, outcome={"ok": True})
    client, _, _ = _app(tmp_path, store=store, service=service)

    response = client.post(f"{PREFIX}/letter/confirm", json={"school": SCHOOL}, headers=_auth(store))

    assert response.status_code == 400
    assert service.confirmed == []


def test_plain_text_is_limited():
    assert len(integration_api.letter_plain_text("<p>" + "a" * 30000 + "</p>")) == integration_api.LETTER_TEXT_LIMIT
