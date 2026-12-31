#include <png.h>
#include <stdlib.h>
#include <math.h>
int main(int argc,char **argv){
 if(argc!=5)return 1;
 int W=atoi(argv[1]),H=atoi(argv[2]),mode=atoi(argv[3]);
 if(W<1||H<1||W>16384||H>16384)return 1;
 unsigned char (*rgb)[W][3]=calloc(H,sizeof *rgb); if(!rgb)return 1;
 srand48(211+mode);
 for(int i=0;i<(int)(W*H*(mode==1?.0024:mode==2?.00036:5500.0/4953600));i++){
 double x=W*drand48(),y=H*drand48(),u=drand48(),t=drand48();
 if(mode==3){double X=(x+atoi(argv[4]))*811/H,Y=y*811/H;if(Y>270+X*X*.000055 || hypot(X-1701,Y-176)<70) continue;}
 double lum=17+75*pow(u,3)+230*pow(u,23),s=.43+.42*pow(u,6);
 if(i<(mode==2?1:14)){lum=440;s=1.04;}
 double col[]={t<.8?.73+.28*t:1,.82+.16*drand48(),t<.8?1:.74};
 int R=i<(mode==2?1:14)?45:u>.92?14:5;
 for(int j=y-R;j<=y+R;j++)for(int k=x-R;k<=x+R;k++){
 if(j<0||j>=H||k<0||k>=W)continue;
 double a=fabs(x-k),b=fabs(y-j),q=(a*a+b*b)/(s*s);
 double core=exp(-q*.5),halo=.07*exp(-q/16)+.016*exp(-q/80);
 if(i<(mode==2?1:14)) halo+=.24*exp(-fmin(a,b)*2-(a+b)/6)+.04*exp(-q/350);
 for(int c=0;c<3;c++)rgb[j][k][c]=fmin(255,rgb[j][k][c]+lum*col[c]*(core+halo*col[c])+.5);
 }}
 png_image im={.version=PNG_IMAGE_VERSION,.width=W,.height=H,.format=PNG_FORMAT_RGB};
 return !png_image_write_to_file(&im,"/dev/stdout",0,rgb,0,NULL);
}
