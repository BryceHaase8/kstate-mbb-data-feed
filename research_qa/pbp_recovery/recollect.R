d <- Sys.getenv("AUDIT_DIR")
sample <- read.csv(file.path(d,"sample.csv"),colClasses="character")
src <- readLines("scripts/collect_2027_advanced.R")
first <- grep("getfield <- function",src,fixed=TRUE)
last <- grep("coordinate_y=getfield",src,fixed=TRUE)
stopifnot(length(first)==1,length(last)==1,last>first)
normalize <- parse(text=src[first:last])
print(packageVersion("hoopR"))
one <- function(i) {
  gid <- sample$id[i]
  tryCatch({
    old <- file.path("data/advanced_2027_pbp/games",paste0(gid,".csv.gz"))
    p <- hoopR::espn_mbb_pbp(game_id=as.numeric(gid))
    if(is.null(p)||!is.data.frame(p)||nrow(p)<50L) {
      writeLines(if(is.data.frame(p)) as.character(nrow(p)) else "0",file.path(d,paste0(gid,".missing")))
      return(NULL)
    }
    if(file.exists(old)) {
      a <- read.csv(gzfile(old),nrows=1,colClasses="character")
      home <- a$home_team_id[1]; away <- a$away_team_id[1]
    } else {
      raw <- jsonlite::fromJSON(paste0("https://site.api.espn.com/apis/site/v2/sports/basketball/mens-college-basketball/summary?event=",gid),simplifyVector=FALSE)
      comp <- raw$header$competitions[[1]]
      stopifnot(as.character(comp$id)==gid,isTRUE(comp$status$type$completed))
      home <- comp$competitors[[which(vapply(comp$competitors,function(x)x$homeAway=="home",logical(1)))]]$team$id
      away <- comp$competitors[[which(vapply(comp$competitors,function(x)x$homeAway=="away",logical(1)))]]$team$id
    }
    eval(normalize)
    stopifnot(nrow(pick)==nrow(p))
    if(any(is.na(pick$period_number))||all(is.na(pick$type_text))||all(is.na(pick$clock_display_value))||length(unique(pick$period_number))<2L) {
      writeLines("collector_rejected",file.path(d,paste0(gid,".missing")))
    } else {
      con<-gzfile(file.path(d,paste0(gid,".csv.gz")),"wt");write.csv(pick,con,row.names=FALSE,na="");close(con)
    }
  },error=function(e)writeLines(conditionMessage(e),file.path(d,paste0(gid,".error"))))
  NULL
}
invisible(parallel::mclapply(seq_len(nrow(sample)),one,mc.cores=3L,mc.preschedule=FALSE))
