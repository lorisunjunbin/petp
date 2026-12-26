"""PYTUBE processor: what it hands to pytubefix for a video download."""
import json
import os
import shutil

import pytest
import pytubefix.request
from pytubefix.innertube import InnerTube

VIDEO_URL = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
TOKEN_INPUT = {"video_url": VIDEO_URL, "po_token": "token-abc", "visitor_data": "visitor-123"}


class _Stop(Exception):
    """Raised in place of a network call, so no request ever leaves the test."""


@pytest.fixture
def make_pytube(make_processor):
    """PYTUBE processor factory; drops any PO Token cache left by a test that never ran the task."""
    processors = []

    def _factory(input_dict):
        proc = make_processor("PYTUBE", json.dumps(input_dict))
        processors.append(proc)
        return proc

    yield _factory
    for proc in processors:
        for token_dir in proc._token_dirs:
            shutil.rmtree(token_dir, ignore_errors=True)


def test_download_options_stay_integers(make_pytube, tmp_path):
    # A task saved from the GUI carries the TPL defaults, numbers included
    proc = make_pytube({"video_url": VIDEO_URL, "download_folder": str(tmp_path), "max_retries": 3, "timeout": 30})

    params = proc._get_parameters()

    # pytubefix does arithmetic on both (e.g. `1 + max_retries`); a string aborts the download
    assert params["max_retries"] == 3
    assert params["timeout"] == 30


def test_youtube_object_is_not_built_on_the_pytubefix_default_client(make_pytube):
    # pytubefix's default client (VISION_OS) lists no pre-merged video+audio stream, so the
    # download fell back to a silent video-only track
    proc = make_pytube({"video_url": VIDEO_URL})

    yt = proc._new_youtube(VIDEO_URL)

    # ANDROID serves a video+audio stream (itag 18) and signs media URLs with a PO Token
    assert yt.client == "ANDROID"


def test_po_token_and_visitor_data_are_handed_to_pytubefix(make_pytube, tmp_path):
    proc = make_pytube({**TOKEN_INPUT, "download_folder": str(tmp_path)})

    params = proc._get_parameters()
    yt = proc._new_youtube(VIDEO_URL, po_token=params["po_token"], visitor_data=params["visitor_data"])

    # pytubefix asks this callable for the (visitorData, poToken) pair on every player request
    assert yt.use_po_token is True
    assert yt.po_token_verifier() == ("visitor-123", "token-abc")


def test_po_token_is_not_overridden_by_a_token_the_library_cached_before(make_pytube):
    proc = make_pytube(TOKEN_INPUT)

    yt = proc._new_youtube(VIDEO_URL, po_token="token-abc", visitor_data="visitor-123")

    # pytubefix loads whatever sits in its shared cache file before it ever asks for a token
    assert yt.token_file != InnerTube().token_file


def test_without_po_token_the_library_is_left_on_its_default_flow(make_pytube):
    proc = make_pytube({"video_url": VIDEO_URL})

    yt = proc._new_youtube(VIDEO_URL)

    # use_po_token without a token makes pytubefix block on a console input() prompt
    assert yt.use_po_token is False


@pytest.mark.parametrize("given", [
    {"po_token": "token-abc"},
    {"visitor_data": "visitor-123"},
    # a token reference that data_chain cannot resolve, next to a literal visitorData
    {"po_token": "{po_token}", "visitor_data": "visitor-123"},
])
def test_an_incomplete_token_pair_never_reaches_the_download(make_pytube, tmp_path, monkeypatch, given):
    proc = make_pytube({"video_url": VIDEO_URL, "download_folder": str(tmp_path), **given})
    monkeypatch.setattr(proc, "_download_single_video",
                        lambda params: pytest.fail("download started with an incomplete token pair"))

    proc.process()

    error = proc.get_data("error")
    assert error and "po_token" in error and "visitor_data" in error


def test_unresolved_po_token_expressions_are_not_sent_to_youtube(make_pytube):
    # "{po_token}" only means something when a data_chain key of that name exists;
    # expression2str hands back the literal text otherwise
    proc = make_pytube({"video_url": VIDEO_URL, "po_token": "{po_token}", "visitor_data": "{visitor_data}"})

    params = proc._get_parameters()

    assert params["po_token"] is None
    assert params["visitor_data"] is None


def test_po_token_expressions_resolve_from_data_chain(make_processor, tmp_path):
    proc = make_processor("PYTUBE", json.dumps(
        {"video_url": VIDEO_URL, "download_folder": str(tmp_path), "po_token": "{po_token}", "visitor_data": "{visitor_data}"}),
        chain={"po_token": "token-abc", "visitor_data": "visitor-123"})

    params = proc._get_parameters()

    assert params["po_token"] == "token-abc"
    assert params["visitor_data"] == "visitor-123"


def test_po_token_cache_is_removed_when_the_task_ends(make_pytube, tmp_path, monkeypatch):
    proc = make_pytube({**TOKEN_INPUT, "download_folder": str(tmp_path)})
    token_dirs = []
    monkeypatch.setattr(proc, "_download_single_video", lambda params: token_dirs.append(os.path.dirname(
        proc._new_youtube(VIDEO_URL, po_token=params["po_token"], visitor_data=params["visitor_data"]).token_file)))

    proc.process()

    assert token_dirs and not any(os.path.exists(d) for d in token_dirs)


def test_po_token_reaches_the_player_request_sent_to_youtube(make_pytube, monkeypatch):
    proc = make_pytube(TOKEN_INPUT)
    sent = []

    def fake_request(url, method=None, headers=None, data=None, timeout=None):
        sent.append(data)
        raise _Stop

    monkeypatch.setattr(pytubefix.request, "_execute_request", fake_request)
    yt = proc._new_youtube(VIDEO_URL, po_token="token-abc", visitor_data="visitor-123")

    with pytest.raises(_Stop):
        yt.vid_info

    # where the YouTube API expects them: visitorData in the client context, poToken at the top level
    assert sent[0]["context"]["client"]["visitorData"] == "visitor-123"
    assert sent[0]["serviceIntegrityDimensions"]["poToken"] == "token-abc"


@pytest.mark.parametrize("entry", ["_download_single_video", "_download_single_video_for_playlist"])
def test_download_entry_points_forward_the_token_pair(make_pytube, tmp_path, monkeypatch, entry):
    proc = make_pytube({**TOKEN_INPUT, "download_folder": str(tmp_path)})
    seen = []

    def recorder(url, **kwargs):
        seen.append(kwargs)
        raise _Stop

    monkeypatch.setattr(proc, "_new_youtube", recorder)
    try:
        getattr(proc, entry)(proc._get_parameters())
    except _Stop:
        pass

    assert seen[0]["po_token"] == "token-abc"
    assert seen[0]["visitor_data"] == "visitor-123"
