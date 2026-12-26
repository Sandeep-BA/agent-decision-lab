import java.text.*; import java.util.*; import java.math.*;
/** Records what MessageFormat does with 30 patterns. Author: Sandeep Belgavi. */
public class MessageFormatProbe {
  static void p(String pat, Object... a){ String r; try { r = new MessageFormat(pat, Locale.US).format(a);} catch(Exception e){ r = e.getClass().getSimpleName()+": "+e.getMessage(); } System.out.println(pat+"  =>  "+r); }
  public static void main(String[] x){
    System.out.println(Runtime.version());
    p("It's case {0}","CASE-2801"); p("It''s case {0}","CASE-2801"); p("Case {0} isn't closed, owner {1}","CASE-2801","Geetha"); p("Can't open {0}, won't retry {1}","CASE-2801","Tanishka");
    p("Order {0}",12345678L); p("Order {0,number,#}",12345678L); p("Order {0}","12345678"); p("Year {0}",2026);
    p("Rate {0}",0.12345); p("Weight {0}",new BigDecimal("1234.56789")); p("Total {0,number,0.00}",new BigDecimal("1234.565")); p("Total {0,number,0.00}",new BigDecimal("1234.575"));
    p("{0} and {1}","a"); p("{0}",(Object)null); p("JSON {\"id\": {0}}",7); p("JSON '{'\"id\": {0,number,#}'}'",7L); p("Trailing quote ' {0}",1); p("{0,number,#.##} '{0}' {0}",1234.5);
    p("{0,choice,0#no cases|1#one case|1<{0} cases}",0); p("{0,choice,0#no cases|1#one case|1<{0} cases}",1); p("{0,choice,0#no cases|1#one case|1<{0} cases}",1200);
    for (Locale l : List.of(Locale.US, Locale.GERMANY, Locale.FRANCE, Locale.of("en","IN"), Locale.of("hi","IN"), Locale.of("ar","EG"))) { String s=new MessageFormat("{0} {1}",l).format(new Object[]{12345678L,1234.5}); System.out.println(l+" => "+s+"  "+s.codePoints().filter(c->c>127).mapToObj(c->String.format("U+%04X",c)).distinct().toList()); }
    System.out.println("static: "+MessageFormat.format("It's {0}",1)+" | String.format: "+String.format("It's %s, order %d", 1, 12345678L));
    MessageFormat m=new MessageFormat("Case {0} isn't closed, owner {1}"); System.out.println("args by index "+m.getFormatsByArgumentIndex().length+" toPattern "+m.toPattern());
    MessageFormat m2=new MessageFormat("{1} only"); System.out.println("args by index "+m2.getFormatsByArgumentIndex().length+" by order "+m2.getFormats().length);
    TimeZone.setDefault(TimeZone.getTimeZone("UTC")); p("At {0}",new Date(0)); p("At {0,date,yyyy-MM-dd}",new Date(0)); p("At {0}",java.time.LocalDate.of(2026,12,27)); p("At {0,date}",java.time.LocalDate.of(2026,12,27));
    p("Curly ’ quote: it’s {0}",5);
  }
}
