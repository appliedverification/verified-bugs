#include <stdio.h>
int main(int argc, char **argv) {
  struct Curl_easy data = {0};
  CURLcode rc = CURLE_OK;
  for(int i=1;i<argc && rc==CURLE_OK;i++)
    rc = Curl_build_unencoding_stack(&data,argv[i]+1,argv[i][0]=='T');
  unsigned count=0;
  for(struct contenc_writer *w=data.req.writer_stack;w;w=w->downstream) {
    if(++count>16) return 2;
  }
  if(rc==CURLE_OUT_OF_MEMORY) return 3;
  printf("%u %s\n",count ? count-1 : 0,rc==CURLE_OK ? "ok":"refused");
  return 0;
}
