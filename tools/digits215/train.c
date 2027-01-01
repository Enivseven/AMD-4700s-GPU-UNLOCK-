#include <stdio.h>
#include <stdint.h>
#include <math.h>
#include <stdlib.h>
#include <string.h>
enum { N=3823, M=1797, H=32 };
static unsigned char train[N][65],test[M][65];
static float w[65][H],v[H+1][10];
static uint32_t seed=4700;
static uint32_t rnd(void){seed^=seed<<13;seed^=seed>>17;seed^=seed<<5;return seed;}
static float init(void){return ((float)(rnd()>>8)/16777216.0f-.5f)*.48f;}
static int step(const unsigned char *r,float rate){
    float x[65],h[H+1]={0},y[10]={0},dh[H]={0};
    for(int k=0;k<64;k++)x[k]=r[k]/16.f;
    x[64]=1;
    for(int k=0;k<65;k++)for(int j=0;j<H;j++)h[j]+=x[k]*w[k][j];
    for(int j=0;j<H;j++)if(h[j]<0)h[j]=0;
    h[H]=1;
    for(int k=0;k<=H;k++)for(int j=0;j<10;j++)y[j]+=h[k]*v[k][j];
    int best=0;
    for(int j=1;j<10;j++)if(y[j]>y[best])best=j;
    if(rate==0)return best;
    float sum=0,mx=y[best];
    for(int j=0;j<10;j++){y[j]=expf(y[j]-mx);sum+=y[j];}
    for(int j=0;j<10;j++)y[j]=rate*((j==r[64])-y[j]/sum);
    for(int k=0;k<H;k++)if(h[k]>0)for(int j=0;j<10;j++)dh[k]+=v[k][j]*y[j];
    for(int k=0;k<=H;k++)for(int j=0;j<10;j++)v[k][j]+=h[k]*y[j];
    for(int k=0;k<65;k++)for(int j=0;j<H;j++)w[k][j]+=x[k]*dh[j];
    return best;
}
static void load(const char *name,void *data,size_t bytes){
    FILE *f=fopen(name,"rb");
    if(!f || fread(data,1,bytes,f)!=bytes || fgetc(f)!=EOF)exit(1);
    fclose(f);
}
int main(void){
    load("tra.bin",train,sizeof(train));
    for(int k=0;k<64;k++)for(int j=0;j<H;j++)w[k][j]=init();
    for(int k=0;k<H;k++)for(int j=0;j<10;j++)v[k][j]=init();
    for(int e=0;e<36;e++){
        for(int i=N-1;i>0;i--){
            unsigned j=rnd()%(i+1);
            unsigned char tmp[65]; memcpy(tmp,train[i],65);memcpy(train[i],train[j],65);memcpy(train[j],tmp,65);
        }
        for(int i=0;i<N;i++)step(train[i],.03f/(1+e*.09f));
    }
    FILE *f=fopen("weights.bin","wb");
    if(!f||fwrite(w,sizeof(w),1,f)!=1||fwrite(v,sizeof(v),1,f)!=1||fclose(f))return 2;
    load("tes.bin",test,sizeof(test));
    int correct=0;
    for(int i=0;i<M;i++)correct+=step(test[i],0)==test[i][64];
    printf("CPU held-out accuracy %d/%d (%.2f%%)\n",correct,M,100.*correct/M);
    return correct<M*0.9;
}
