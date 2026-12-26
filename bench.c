/* TLS 1.3 full-handshake benchmark (OpenSSL 3.6). Usage:
   server: bench s <port> <chain.pem> <key> <groups> <n>
   client: bench c <host> <port> <groups> <cafile> <n> <out.csv>      */
#include <openssl/ssl.h>
#include <openssl/err.h>
#include <arpa/inet.h>
#include <netinet/in.h>
#include <netinet/tcp.h>
#include <sys/resource.h>
#include <sys/socket.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
static double now(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return t.tv_sec+t.tv_nsec/1e9;}
static double cpu(void){struct rusage r;getrusage(RUSAGE_SELF,&r);return r.ru_utime.tv_sec+r.ru_utime.tv_usec/1e6+r.ru_stime.tv_sec+r.ru_stime.tv_usec/1e6;}
static void die(const char*m){fprintf(stderr,"%s\n",m);ERR_print_errors_fp(stderr);exit(1);}
int main(int argc,char**argv){
  if(argc<2)die("args");
  int one=1;
  if(argv[1][0]=='s'){
    int port=atoi(argv[2]),n=atoi(argv[6]);
    SSL_CTX*ctx=SSL_CTX_new(TLS_server_method());
    SSL_CTX_set_min_proto_version(ctx,TLS1_3_VERSION);
    if(SSL_CTX_use_certificate_chain_file(ctx,argv[3])!=1)die("chain");
    if(SSL_CTX_use_PrivateKey_file(ctx,argv[4],SSL_FILETYPE_PEM)!=1)die("key");
    if(SSL_CTX_set1_groups_list(ctx,argv[5])!=1)die("groups");
    if(SSL_CTX_set_ciphersuites(ctx,getenv("SUITE")?getenv("SUITE"):"TLS_AES_256_GCM_SHA384")!=1)die("suite");
    SSL_CTX_set_options(ctx,SSL_OP_NO_TICKET);SSL_CTX_set_num_tickets(ctx,0);
    SSL_CTX_set_session_cache_mode(ctx,SSL_SESS_CACHE_OFF);
    int ls=socket(AF_INET,SOCK_STREAM,0);setsockopt(ls,SOL_SOCKET,SO_REUSEADDR,&one,4);
    struct sockaddr_in a={0};a.sin_family=AF_INET;a.sin_port=htons(port);a.sin_addr.s_addr=htonl(INADDR_LOOPBACK);
    if(bind(ls,(void*)&a,sizeof a)||listen(ls,64))die("bind");
    printf("READY\n");fflush(stdout);
    double c0=cpu();int ok=0;
    for(int i=0;i<n;i++){
      int s=accept(ls,0,0);setsockopt(s,IPPROTO_TCP,TCP_NODELAY,&one,4);
      SSL*ssl=SSL_new(ctx);SSL_set_fd(ssl,s);
      if(SSL_accept(ssl)==1){ok++;char b[16];SSL_read(ssl,b,sizeof b);}
      SSL_shutdown(ssl);SSL_free(ssl);close(s);
    }
    printf("SERVER ok=%d cpu_ms_per_hs=%.4f\n",ok,(cpu()-c0)*1000/n);
    return 0;
  }
  const char*host=argv[2];int port=atoi(argv[3]),n=atoi(argv[6]);
  SSL_CTX*ctx=SSL_CTX_new(TLS_client_method());
  SSL_CTX_set_min_proto_version(ctx,TLS1_3_VERSION);
  if(SSL_CTX_set1_groups_list(ctx,argv[4])!=1)die("groups");
  if(SSL_CTX_set_ciphersuites(ctx,getenv("SUITE")?getenv("SUITE"):"TLS_AES_256_GCM_SHA384")!=1)die("suite");
  if(SSL_CTX_load_verify_locations(ctx,argv[5],NULL)!=1)die("ca");
  SSL_CTX_set_verify(ctx,SSL_VERIFY_PEER,NULL);
  SSL_CTX_set_session_cache_mode(ctx,SSL_SESS_CACHE_OFF);
  FILE*f=fopen(argv[7],"w");fprintf(f,"i,tcp_ms,tls_ms,c2s_bytes,s2c_bytes,client_cpu_ms,group,suite\n");
  for(int i=0;i<n;i++){
    int s=socket(AF_INET,SOCK_STREAM,0);setsockopt(s,IPPROTO_TCP,TCP_NODELAY,&one,4);
    struct sockaddr_in a={0};a.sin_family=AF_INET;a.sin_port=htons(port);inet_pton(AF_INET,host,&a.sin_addr);
    double t0=now();
    if(connect(s,(void*)&a,sizeof a))die("connect");
    double t1=now();
    SSL*ssl=SSL_new(ctx);SSL_set_fd(ssl,s);SSL_set_tlsext_host_name(ssl,"server.test");SSL_set1_host(ssl,"server.test");
    double c0=cpu();
    if(SSL_connect(ssl)!=1)die("handshake");
    double t2=now(),c1=cpu();
    BIO*rb=SSL_get_rbio(ssl),*wb=SSL_get_wbio(ssl);
    const char*g=SSL_get0_group_name(ssl);
    fprintf(f,"%d,%.4f,%.4f,%lu,%lu,%.4f,%s,%s\n",i,(t1-t0)*1000,(t2-t1)*1000,(unsigned long)BIO_number_written(wb),(unsigned long)BIO_number_read(rb),(c1-c0)*1000,g?g:"?",SSL_get_cipher_name(ssl));
    SSL_write(ssl,"x",1);SSL_shutdown(ssl);SSL_free(ssl);close(s);
  }
  fclose(f);return 0;
}
