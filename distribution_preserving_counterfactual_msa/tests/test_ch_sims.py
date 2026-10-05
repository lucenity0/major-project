from common import ch_sims


def test_label_csv_has_no_header_and_keeps_ids_as_strings(tmp_path):
    path = tmp_path / "label.csv"
    path.write_text(
        "video_0001,0001,我不想嫁给李茶,-1.0,-1.0,-1.0,-1.0,Negative,train\r\n"
        "video_0001,0003,有那么明显吗？,0.2,0.0,0.4,-0.2,Positive,test\r\n",
        encoding="utf-8",
    )
    df = ch_sims.load_label_csv(path)
    assert len(df) == 2  # the first line is data, not a header
    assert list(df.columns) == ["id", *ch_sims.LABEL_CSV_COLUMNS]
    assert df.loc[0, "id"] == "video_0001$_$0001"
    assert df.loc[1, "clip_id"] == "0003"  # leading zeros survive
    assert df.loc[1, "label_A"] == 0.4 and df.loc[1, "mode"] == "test"


def test_committed_exclusions_follow_the_supervisor_decision():
    # issue #3, 2026-10-05: one misaligned validation sample everywhere; the train copy of a test clip from training
    assert ch_sims.excluded_ids("eval") == {"video_0027$_$0010"}
    assert ch_sims.excluded_ids("train") == {"video_0027$_$0010", "video_0049$_$0008"}
    assert "video_0049$_$0007" not in ch_sims.excluded_ids("train") | ch_sims.excluded_ids("eval")  # test copy stays


def test_unknown_exclusion_scope_is_rejected(tmp_path):
    path = tmp_path / "x.csv"
    path.write_text("id,split,scope,reason,evidence,decided_by,decided_on\na,train,typo,r,e,d,2026-01-01\n", encoding="utf-8")
    import pytest

    with pytest.raises(ValueError):
        ch_sims.load_exclusions(path)


def test_sample_id_and_raw_clip_path():
    assert ch_sims.sample_id("video_0012", "0007") == "video_0012$_$0007"
    path = ch_sims.raw_clip_path("data/raw/CH-SIMS/Raw", "video_0012", "0007")
    assert path.parts[-3:] == ("Raw", "video_0012", "0007.mp4")
