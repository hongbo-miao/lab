from model.attention import create_causal_mask


class TestCreateCausalMask:
    def test_causal_mask_hides_future_tokens(self) -> None:
        assert create_causal_mask(2).tolist() == [[[True, False], [True, True]]]
