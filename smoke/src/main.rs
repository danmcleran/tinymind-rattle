//! Exercises the default slice of tinymind (see sync.sh). Rattle builds it in
//! //smoke and rustc in ../smoke-cargo; compare.sh checks they print the same.
//! The Q formats print their raw LSBs, so the output has no float formatting,
//! except the `to_f64` lines at the end.

use tinymind::activation::{Activation, Linear, Relu, Sigmoid, Tanh};
use tinymind::int8::{QAdd, QDense, QResizeBilinear2D, Requantizer};
use tinymind::qformat::{Q8_8, Q16_16, Saturating, Scalar, Sqrt};
use tinymind::rand::GlibcRand;

fn q16(x: f64) -> Q16_16 {
    Q16_16::from_f64_trunc(x)
}

fn main() {
    let a = q16(3.25);
    let b = q16(-1.5);
    println!("q16 a={a} b={b}");
    println!("q16 add={} sub={} mul={} div={}", a + b, a - b, a * b, a / b);
    println!(
        "q16 mul_nearest={} mul_toward_zero={}",
        a.mul_round_nearest(b),
        a.mul_round_toward_zero(b)
    );
    println!("q16 mul_int={} div_int={}", a.mul_int(7), a.div_int(3));
    println!("q16 sqrt(2)={} sqrt(a)={}", q16(2.0).sqrt(), a.sqrt());
    println!("q16 pow2_neg(5)={}", <Q16_16 as Scalar>::pow2_neg(5));

    let c = Q8_8::from_int(100);
    let d = Q8_8::from_int(50);
    println!("q8 add={} sat_add={}", c + Q8_8::from_int(-20), Saturating(c) + Saturating(d));
    println!("q8 sat_mul={} sat_sub={}", Saturating(c) * Saturating(d), Saturating(Q8_8::from_int(-100)) - Saturating(d));

    // The activation tables, across and past their range of -6..6.
    let mut x = -8.0;
    while x <= 8.0 {
        let v = q16(x);
        println!(
            "act x={v} tanh={} sigmoid={} relu={} linear={} dtanh={} dsigmoid={}",
            <Tanh as Activation<Q16_16>>::activate(v),
            <Sigmoid as Activation<Q16_16>>::activate(v),
            <Relu as Activation<Q16_16>>::activate(v),
            <Linear as Activation<Q16_16>>::activate(v),
            <Tanh as Activation<Q16_16>>::derivative(v),
            <Sigmoid as Activation<Q16_16>>::derivative(v),
        );
        let w = Q8_8::from_f64_trunc(x);
        println!(
            "act8 x={w} tanh={} sigmoid={}",
            <Tanh as Activation<Q8_8>>::activate(w),
            <Sigmoid as Activation<Q8_8>>::activate(w),
        );
        x += 0.375;
    }

    // glibc's rand(): with seed 1 the first value is 1804289383.
    let mut rng = GlibcRand::new(1);
    for i in 0..8 {
        println!("rand[{i}]={}", rng.next_i32());
    }

    // int8 layers, at values where one rounding and two can differ. A shift of 3
    // over a multiplier of 2^30 is a sixteenth.
    let requantizer = Requantizer { multiplier: 1 << 30, shift: 3, zero_point: 0, qmin: -128, qmax: 127 };
    for start in [-40, 0] {
        let mut row = [0i8; 40];
        for (i, y) in row.iter_mut().enumerate() {
            *y = requantizer.apply(start + i as i32);
        }
        println!("requantized from {start}: {row:?}");
    }
    let weights = [[1i8, 0], [1, 1], [-1, 2]];
    let dense = QDense { weights: &weights, biases: None, input_zero_point: 0, requantizer };
    let add = QAdd {
        input_a_zero_point: 0,
        input_b_zero_point: 0,
        left_shift: 0,
        input_a_multiplier: 1 << 30,
        input_a_shift: 1,
        input_b_multiplier: 1 << 30,
        input_b_shift: 2,
        output_requantizer: Requantizer { multiplier: 1 << 30, shift: 0, ..requantizer },
    };
    for v in [-55i8, -23, -11, -7, 3, 7, 11, 23] {
        let mut y = [0i8; 3];
        dense.forward(&[v, 4], &mut y);
        let mut sum = [0i8; 2];
        add.forward(&[v, 10], &[7, v], &mut sum);
        let mut wide = [[[0i8; 1]; 4]; 1];
        QResizeBilinear2D::<false, false>.forward(&[[[v], [v + 1]]], &mut wide);
        println!("int8 v={v} dense={y:?} add={sum:?} resize={wide:?}");
    }

    println!("f64 {} {} {}", a.to_f64(), b.to_f64(), (a * b).to_f64());
}
