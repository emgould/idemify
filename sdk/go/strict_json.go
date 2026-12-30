package ris

import (
 "bytes"
 "encoding/json"
 "fmt"
 "io"
 "strconv"
 "unicode/utf8"
)

// Validate Unicode escapes before encoding/json can replace unpaired surrogates.
func strictJSON(b []byte) error {
 if !utf8.Valid(b)||!json.Valid(b){return fmt.Errorf("invalid JSON or UTF-8")}
 in:=false
 for i:=0;i<len(b);i++{
  if b[i]=='"'{in=!in;continue}
  if !in||b[i]!='\\'{continue}
  i++
  if b[i]!='u'{continue}
  n,_:=strconv.ParseUint(string(b[i+1:i+5]),16,16);i+=4
  if n>=0xDC00&&n<=0xDFFF{return fmt.Errorf("unpaired surrogate")}
  if n>=0xD800&&n<=0xDBFF{
   if i+6>=len(b)||b[i+1]!='\\'||b[i+2]!='u'{return fmt.Errorf("unpaired surrogate")}
   low,_:=strconv.ParseUint(string(b[i+3:i+7]),16,16)
   if low<0xDC00||low>0xDFFF{return fmt.Errorf("unpaired surrogate")};i+=6
  }
 }
 d:=json.NewDecoder(bytes.NewReader(b));d.UseNumber()
 var value func(int)error
 value=func(depth int)error{
  if depth>64{return fmt.Errorf("JSON nesting limit")}
  t,e:=d.Token();if e!=nil{return e}
  switch t{
  case json.Delim('{'):
   seen:=map[string]bool{}
   for d.More(){k,e:=d.Token();if e!=nil{return e};s,ok:=k.(string);if !ok||seen[s]{return fmt.Errorf("duplicate or invalid key")};seen[s]=true;if e=value(depth+1);e!=nil{return e}}
   _,e=d.Token();return e
  case json.Delim('['):
   for d.More(){if e=value(depth+1);e!=nil{return e}};_,e=d.Token();return e
  };return nil
 }
 if e:=value(0);e!=nil{return e};if _,e:=d.Token();e!=io.EOF{return fmt.Errorf("trailing JSON")};return nil
}
