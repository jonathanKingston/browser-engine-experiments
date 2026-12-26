mod before {include!("counter-check-before.rs");}
mod after {
    include!("counter-check-after.rs");
    pub(super) fn budget_assertions() {
        let mut text="x".repeat(MAX_COUNTER_BYTES-1);
        assert!(append_counter_symbol(&mut text,"é",1).is_none());
        assert_eq!(text.len(),MAX_COUNTER_BYTES-1);
        assert!(append_counter_symbol(&mut text,"x",1).is_some());
        assert_eq!(text.len(),MAX_COUNTER_BYTES);
        assert!(append_counter_symbol(&mut text,"x",1).is_none());
        assert!(!repeated_symbol_fits("","😀",usize::MAX));
        assert!(!repeated_symbol_fits(&"x".repeat(MAX_COUNTER_BYTES+1),"",0));
    }
}
fn main() {
    let before_types=[before::SymbolsType::Cyclic,before::SymbolsType::Fixed,before::SymbolsType::Symbolic,before::SymbolsType::Alphabetic,before::SymbolsType::Numeric];
    let after_types=[after::SymbolsType::Cyclic,after::SymbolsType::Fixed,after::SymbolsType::Symbolic,after::SymbolsType::Alphabetic,after::SymbolsType::Numeric];
    let mut comparisons=0;
    for (b,a) in before_types.into_iter().zip(after_types) {
        for v in [i32::MIN,-1,0,1,2,60,1000,1001,i32::MAX] {
            for symbols in [vec![],vec![String::new()],vec!["x".into()],vec!["😀".into(),"中".into()]] {
                let mut bout=String::from("prefix ");let mut aout=bout.clone();
                before::format_symbols(v,b,&symbols,&mut bout);after::format_symbols(v,a,&symbols,&mut aout);
                assert_eq!(bout,aout,"unchanged {a:?} value={v} symbols={symbols:?}");comparisons+=1;
            }
        }
    }
    println!("PASS {comparisons} unchanged format_symbols comparisons, including i32 bounds and multibyte symbols");
    for n in [0,1,60,1000,1001,i32::MAX] {
        for s in ["","x","😀"] {assert_eq!(before::pad("1".into(),n,s),after::pad("1".into(),n,s));}
    }
    for value in [i32::MIN,-1,0,1,5,60,1000,1001,i32::MAX] {
        for p in [vec![(1,"x".into()),(0,"z".into())],vec![(5,"五".into()),(1,"一".into())],vec![(0,String::new())]] {
            assert_eq!(before::additive(value,&p),after::additive(value,&p));
        }
    }
    println!("PASS 18 padding and 27 additive unchanged comparisons");
    for bytes in [0,1,1024,8192] {
        let symbol="x".repeat(bytes);let b=before::pad("1".into(),1000,&symbol).unwrap();let a=after::pad("1".into(),1000,&symbol).unwrap();
        assert!(a.len()<=65536);if b.len()>65536 {assert_eq!(a,"1");}else{assert_eq!(a,b);}
        println!("paired padding symbol_bytes={bytes} before_bytes={} after_bytes={}",b.len(),a.len());
        let pairs=vec![(1,symbol.clone())];let b=before::additive(1000,&pairs).unwrap();let a=after::additive(1000,&pairs).unwrap();
        assert!(a.len()<=65536);if b.len()>65536 {assert_eq!(a,"1000");}else{assert_eq!(a,b);}
        println!("paired additive symbol_bytes={bytes} before_bytes={} after_bytes={}",b.len(),a.len());
        let mut b=String::new();let mut a=String::new();before::format_symbols(1000,before::SymbolsType::Symbolic,&[symbol.clone()],&mut b);after::format_symbols(1000,after::SymbolsType::Symbolic,&[symbol],&mut a);
        assert!(a.len()<=65536);if b.len()>65536{assert_eq!(a,"1000");}else{assert_eq!(a,b);}
        println!("paired symbolic symbol_bytes={bytes} before_bytes={} after_bytes={}",b.len(),a.len());
    }
    for bytes in [65535,65536] {
        let symbol="x".repeat(bytes);
        let result=after::pad("1".into(),2,&symbol).unwrap();assert_eq!(result.len(),if bytes==65535{65536}else{1});
    }
    let symbol="😀".repeat(60);let mut text=String::new();after::format_symbols(1,after::SymbolsType::Symbolic,&[symbol.clone()],&mut text);assert_eq!(text,symbol);
    for ty in [after::SymbolsType::Cyclic,after::SymbolsType::Fixed,after::SymbolsType::Alphabetic,after::SymbolsType::Numeric] {
        let mut text=String::from("prefix ");after::format_symbols(i32::MAX,ty,&["x".repeat(65537),"y".repeat(65537)],&mut text);assert!(text.len()<=65536+7);assert!(text.starts_with("prefix "));
    }
    for bytes in [32768,32769] {
        let pairs=vec![(2,"x".repeat(bytes)),(1,"y".repeat(bytes))];
        let b=before::additive(3,&pairs).unwrap();let a=after::additive(3,&pairs).unwrap();
        if bytes==32768 { assert_eq!(a,b);assert_eq!(a.len(),65536); }
        else { assert_eq!(b.len(),65538);assert_eq!(a,"3"); }
    }
    let text="😀".repeat(16383);
    assert_eq!(after::pad(text.clone(),16384,"😀").unwrap().len(),65536);
    assert_eq!(after::pad(text,16385,"😀").unwrap(),"1");
    after::budget_assertions();
    println!("PASS exact byte boundary, cumulative additive/pad budget, checked arithmetic, required 60 Unicode codepoints, all symbol algorithms and fallback prefix preservation");
}
