// Isolate the upstream stack builder. No networking, codecs, or heap.
#include <stddef.h>
#include <strings.h>
#include <ctype.h>
#define ISBLANK(c) isblank((unsigned char)(c))
#define ISSPACE(c) isspace((unsigned char)(c))
#define strncasecompare(a,b,n) (!strncasecmp(a,b,n))
#define TRUE 1
typedef enum { CURLE_OK, CURLE_BAD_CONTENT_ENCODING, CURLE_OUT_OF_MEMORY } CURLcode;
struct content_encoding { int unused; };
struct contenc_writer { unsigned order; struct contenc_writer *downstream; };
struct SingleRequest {
  int chunk;
  struct contenc_writer *writer_stack;
  DEPTH_FIELD
};
struct Curl_easy {
  struct SingleRequest req;
  struct contenc_writer pool[16];
  unsigned next;
};
static const struct content_encoding client_encoding, error_encoding, dummy;
static void Curl_httpchunk_init(struct Curl_easy *d) { (void)d; }
static void failf(struct Curl_easy *d, const char *s, ...) { (void)d; (void)s; }
static const struct content_encoding *find_encoding(const char *s, size_t n) {
  (void)s; (void)n; return &dummy;
}
static struct contenc_writer *new_unencoding_writer(struct Curl_easy *d,
    const struct content_encoding *e, struct contenc_writer *tail, unsigned order) {
  (void)e;
  if(d->next == 16) return NULL;
  struct contenc_writer *w = &d->pool[d->next++];
  w->order = order;
  w->downstream = tail;
  return w;
}
