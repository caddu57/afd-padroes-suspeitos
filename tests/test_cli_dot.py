from afd.cli import main


def test_dot_com_padroes_pequenos(tmp_path):
    out = tmp_path / "pequeno.dot"
    assert main(["--dot", str(out), "--padroes", "he", "she", "his", "hers"]) == 0
    txt = out.read_text(encoding="utf-8")
    assert "digraph AFD" in txt
    assert txt.count("doublecircle") == 4  # he, she(+he), his, hers


def test_dot_completo_tem_retornos(tmp_path):
    out = tmp_path / "completo.dot"
    main(["--dot", str(out), "--padroes", "he", "she", "--completo"])
    assert "style=dashed" in out.read_text(encoding="utf-8")
