// Author: Sandeep Belgavi. StringTokenizer and Scanner on the same record.
import java.util.*;
public class TokProbe { public static void main(String[] a){ String row="CASE-1042,Jenya,refund,,"; StringTokenizer t=new StringTokenizer(row,","); int n=0; while(t.hasMoreTokens()){t.nextToken();n++;} System.out.println("StringTokenizer tokens="+n);
 String mid="CASE-1042,,refund"; t=new StringTokenizer(mid,","); n=0; while(t.hasMoreTokens()){t.nextToken();n++;} System.out.println("StringTokenizer middle-empty tokens="+n);
 Scanner s=new Scanner(row).useDelimiter(","); List<String> l=new ArrayList<>(); while(s.hasNext()) l.add(s.next()); System.out.println("Scanner tokens="+l.size()+" "+l); } }
