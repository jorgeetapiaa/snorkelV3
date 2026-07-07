
#include "radiocal.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int main(int argc, char **argv) {
    const char *config_path = NULL; int rebuild = 0;
    for(int i=1;i<argc;i++){
        if(strcmp(argv[i],"--config")==0 && i+1<argc) config_path=argv[++i];
        else if(strcmp(argv[i],"--rebuild")==0) rebuild=1;
        else { fprintf(stderr,"usage: %s --config /absolute/path [--rebuild]\n",argv[0]); return 2; }
    }
    if(!config_path || config_path[0] != '/') { fprintf(stderr,"config_path_required\n"); return 2; }
    char err[512]="";
    RadiocalConfig cfg;
    if(config_load(config_path,&cfg,err,sizeof(err))!=0){ fprintf(stderr,"%s\n",err); return 3; }
    if(config_validate(&cfg,err,sizeof(err))!=0){ cleanup_outputs(&cfg,0); fprintf(stderr,"%s\n",err); return 4; }
    char *body=NULL;
    if(api_fetch(&cfg,&body,err,sizeof(err))!=0){ cleanup_outputs(&cfg,0); fprintf(stderr,"%s\n",err); return 5; }
    SpectraResponse resp;
    if(parse_spectra(body,&cfg,&resp,err,sizeof(err))!=0){ free(body); cleanup_outputs(&cfg,0); fprintf(stderr,"%s\n",err); return 6; }
    free(body);
    int st=state_check(&cfg,resp.source_digest,rebuild,err,sizeof(err));
    if(st==0){ spectra_free(&resp); printf("resume:complete\n"); return 0; }
    if(st<0){ spectra_free(&resp); cleanup_outputs(&cfg,1); fprintf(stderr,"%s\n",err); return 7; }
    FitResult fit;
    if(fit_observations(resp.observations,resp.observation_count,&cfg,&fit,err,sizeof(err))!=0){ spectra_free(&resp); cleanup_outputs(&cfg,0); fprintf(stderr,"%s\n",err); return 8; }
    char output_digest[32];
    if(write_canonical_json(&cfg,&resp,&fit,output_digest,err,sizeof(err))!=0){ spectra_free(&resp); cleanup_outputs(&cfg,0); fprintf(stderr,"%s\n",err); return 9; }
    if(persist_database(&cfg,&resp,&fit,output_digest,err,sizeof(err))!=0){ spectra_free(&resp); cleanup_outputs(&cfg,0); fprintf(stderr,"%s\n",err); return 10; }
    if(state_write(&cfg,resp.source_digest,output_digest,err,sizeof(err))!=0){ spectra_free(&resp); cleanup_outputs(&cfg,0); fprintf(stderr,"%s\n",err); return 11; }
    printf("complete:%s:%s\n",cfg.run_id,output_digest);
    spectra_free(&resp);
    return 0;
}
