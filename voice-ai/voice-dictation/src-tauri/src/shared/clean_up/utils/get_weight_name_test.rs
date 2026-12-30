use super::get_weight_name;

#[test]
fn names_the_weights_of_a_layer() {
    assert_eq!(
        get_weight_name("model.layers.12.self_attn.o_proj.weight"),
        "blk.12.attn_output.weight"
    );
    assert_eq!(
        get_weight_name("model.layers.0.post_attention_layernorm.weight"),
        "blk.0.ffn_norm.weight"
    );
}

#[test]
fn names_the_other_weights() {
    assert_eq!(get_weight_name("model.norm.weight"), "output_norm.weight");
}
