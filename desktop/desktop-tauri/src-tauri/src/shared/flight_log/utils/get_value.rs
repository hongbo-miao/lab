use px4_ulog::full_parser::SomeVec;

pub fn get_value(values: &SomeVec, index: usize) -> Option<f64> {
    let value = match values {
        SomeVec::Int8(values) => f64::from(*values.get(index)?),
        SomeVec::UInt8(values) => f64::from(*values.get(index)?),
        SomeVec::Int16(values) => f64::from(*values.get(index)?),
        SomeVec::UInt16(values) => f64::from(*values.get(index)?),
        SomeVec::Int32(values) => f64::from(*values.get(index)?),
        SomeVec::UInt32(values) => f64::from(*values.get(index)?),
        SomeVec::Int64(values) => *values.get(index)? as f64,
        SomeVec::UInt64(values) => *values.get(index)? as f64,
        SomeVec::Float(values) => f64::from(*values.get(index)?),
        SomeVec::Double(values) => *values.get(index)?,
        SomeVec::Bool(values) => f64::from(u8::from(*values.get(index)?)),
        SomeVec::Char(_) => return None,
    };
    value.is_finite().then_some(value)
}
