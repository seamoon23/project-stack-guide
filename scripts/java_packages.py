#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Maven·Gradle 의존성 → 그 jar 가 제공하는 Java 패키지 대응표.

groupId·artifactId 로 패키지를 추측하면 틀린다. 예) com.google.code.gson:gson → com.google.gson,
egovframework.rte.fdl.crypto → egovframework.rte.fdl.cryptography.
그래서 jar 안의 클래스 경로로 확인한 것만 적고, 표에 없는 의존성은 '확인 필요'로 남긴다.
(ojdbc7·10·11 과 mysql-connector-j 는 같은 드라이버의 다른 버전 jar 로 확인)

적지 않는 것: 클래스가 없는 묶음(starter·bom), 로거 연결용(log4j-slf4j-impl 등),
패키지가 다른 jar 와 겹쳐 import 로 구분할 수 없는 것(itext-pdfa·itext-xtra 등).
"""

# "groupId:artifactId ..." → 패키지 접두어. groupId 가 * 면 아무 groupId 나 받는다
# (JDBC 드라이버·상용 jar 처럼 저장소마다 groupId 를 임의로 붙이는 것만).
_TABLE = """
*:aspose-cells = com.aspose.cells
com.artofsolving:jodconverter = com.artofsolving.jodconverter
com.fasterxml.jackson.core:jackson-annotations = com.fasterxml.jackson.annotation
com.fasterxml.jackson.core:jackson-core = com.fasterxml.jackson.core
com.fasterxml.jackson.core:jackson-databind = com.fasterxml.jackson.databind
com.fasterxml.jackson.dataformat:jackson-dataformat-xml = com.fasterxml.jackson.dataformat.xml
com.google.code.gson:gson = com.google.gson
com.google.guava:guava = com.google.common
com.googlecode.json-simple:json-simple org.apache.clerezza.ext:org.json.simple = org.json.simple
com.googlecode.log4jdbc:log4jdbc org.bgee.log4jdbc-log4j2:log4jdbc-log4j2-jdbc4 org.bgee.log4jdbc-log4j2:log4jdbc-log4j2-jdbc4.1 = net.sf.log4jdbc
com.h2database:h2 = org.h2
com.ibm.icu:icu4j = com.ibm.icu
com.itextpdf:itextpdf = com.itextpdf.text com.itextpdf.awt com.itextpdf.xmp
com.itextpdf:forms = com.itextpdf.forms
com.itextpdf:html2pdf = com.itextpdf.html2pdf
com.itextpdf:io = com.itextpdf.io
com.itextpdf:kernel = com.itextpdf.kernel
com.itextpdf:layout = com.itextpdf.layout
com.itextpdf:styled-xml-parser = com.itextpdf.styledxmlparser
com.itextpdf:svg = com.itextpdf.svg
com.itextpdf:xmlworker com.itextpdf.tool:xmlworker = com.itextpdf.tool.xml
com.jayway.jsonpath:json-path = com.jayway.jsonpath
com.lowagie:itext = com.lowagie
com.navercorp.lucy:lucy-xss-servlet = com.navercorp.lucy.security.xss.servletfilter
com.sun.mail:javax.mail javax.mail:mail = javax.mail com.sun.mail
javax.mail:javax.mail-api = javax.mail
commons-beanutils:commons-beanutils = org.apache.commons.beanutils
commons-codec:commons-codec = org.apache.commons.codec
commons-collections:commons-collections = org.apache.commons.collections
commons-dbcp:commons-dbcp = org.apache.commons.dbcp
commons-digester:commons-digester = org.apache.commons.digester
commons-fileupload:commons-fileupload = org.apache.commons.fileupload
commons-io:commons-io = org.apache.commons.io
commons-lang:commons-lang = org.apache.commons.lang
commons-logging:commons-logging = org.apache.commons.logging
commons-validator:commons-validator = org.apache.commons.validator
core.log:log4sql = core.log
cubrid:cubrid-jdbc cubrid.jdbc:cubrid_jdbc = cubrid.jdbc cubrid.sql
egovframework.rte:egovframework.rte.fdl.access = egovframework.rte.fdl.access
egovframework.rte:egovframework.rte.fdl.cmmn = egovframework.rte.fdl.cmmn
egovframework.rte:egovframework.rte.fdl.crypto = egovframework.rte.fdl.cryptography
egovframework.rte:egovframework.rte.fdl.excel = egovframework.rte.fdl.excel
egovframework.rte:egovframework.rte.fdl.idgnr = egovframework.rte.fdl.idgnr
egovframework.rte:egovframework.rte.fdl.property = egovframework.rte.fdl.property
egovframework.rte:egovframework.rte.fdl.security = egovframework.rte.fdl.security
egovframework.rte:egovframework.rte.fdl.string = egovframework.rte.fdl.string
egovframework.rte:egovframework.rte.psl.dataaccess = egovframework.rte.psl.dataaccess egovframework.rte.psl.orm
egovframework.rte:egovframework.rte.ptl.mvc = egovframework.rte.ptl.mvc
org.egovframe.rte:org.egovframe.rte.fdl.crypto = org.egovframe.rte.fdl.cryptography
org.egovframe.rte:org.egovframe.rte.fdl.excel = org.egovframe.rte.fdl.excel
org.egovframe.rte:org.egovframe.rte.fdl.idgnr = org.egovframe.rte.fdl.idgnr
org.egovframe.rte:org.egovframe.rte.fdl.property = org.egovframe.rte.fdl.property
org.egovframe.rte:org.egovframe.rte.psl.dataaccess = org.egovframe.rte.psl.dataaccess org.egovframe.rte.psl.orm
org.egovframe.rte:org.egovframe.rte.ptl.mvc = org.egovframe.rte.ptl.mvc
io.github.dheid:blowfishj = net.sourceforge.blowfishj
io.jsonwebtoken:jjwt io.jsonwebtoken:jjwt-api = io.jsonwebtoken
javax.annotation:javax.annotation-api = javax.annotation
javax.servlet:javax.servlet-api javax.servlet:servlet-api = javax.servlet
javax.servlet.jsp:javax.servlet.jsp-api = javax.servlet.jsp
javax.servlet.jsp:jsp-api = javax.servlet.jsp javax.el
javax.servlet:jstl = javax.servlet.jsp.jstl org.apache.taglibs.standard
javax.servlet.jsp.jstl:jstl-api = javax.servlet.jsp.jstl
taglibs:standard org.apache.taglibs:taglibs-standard-impl = org.apache.taglibs.standard
javax.transaction:jta = javax.transaction
javax.validation:validation-api = javax.validation
javax.xml.bind:jaxb-api = javax.xml.bind
jdbc.tibero:tibero = com.tmax.tibero
junit:junit = org.junit junit.framework
log4j:log4j org.slf4j:log4j-over-slf4j = org.apache.log4j
*:mysql-connector-java *:mysql-connector-j = com.mysql
*:ojdbc *:ojdbc6 *:ojdbc7 *:ojdbc8 *:ojdbc10 *:ojdbc11 = oracle.jdbc oracle.sql
*:orai18n = oracle.i18n
org.mariadb.jdbc:mariadb-java-client = org.mariadb.jdbc
org.postgresql:postgresql = org.postgresql
net.sf.json-lib:json-lib = net.sf.json
net.sf.json-lib:json-lib-ext-spring = net.sf.json.spring
net.sf.jxls:jxls-core = net.sf.jxls
net.sf.jxls:jxls-reader = net.sf.jxls.reader
net.sourceforge.jexcelapi:jxl = jxl
org.antlr:antlr = org.antlr
org.apache.commons:commons-compress = org.apache.commons.compress
org.apache.commons:commons-dbcp2 = org.apache.commons.dbcp2
org.apache.commons:commons-email = org.apache.commons.mail
org.apache.commons:commons-imaging = org.apache.commons.imaging
org.apache.commons:commons-jexl3 = org.apache.commons.jexl3
org.apache.commons:commons-lang3 = org.apache.commons.lang3
org.apache.commons:commons-math3 = org.apache.commons.math3
org.apache.commons:commons-text = org.apache.commons.text
org.apache.httpcomponents:httpclient = org.apache.http.client org.apache.http.conn org.apache.http.auth org.apache.http.cookie org.apache.http.impl.client org.apache.http.impl.conn org.apache.http.impl.auth org.apache.http.impl.cookie org.apache.http.impl.execchain
org.apache.httpcomponents:httpclient-cache = org.apache.http.client.cache org.apache.http.impl.client.cache
org.apache.httpcomponents:httpcore = org.apache.http
org.apache.logging.log4j:log4j-api = org.apache.logging.log4j
org.apache.logging.log4j:log4j-core = org.apache.logging.log4j.core
org.apache.mina:mina-core = org.apache.mina
org.apache.poi:poi = org.apache.poi
org.apache.poi:poi-ooxml = org.apache.poi.xssf org.apache.poi.xwpf org.apache.poi.xslf org.apache.poi.xddf org.apache.poi.xdgf org.apache.poi.openxml4j org.apache.poi.ooxml org.apache.poi.poifs.crypt.dsig
org.apache.tiles:tiles-core = org.apache.tiles.definition org.apache.tiles.evaluator org.apache.tiles.impl org.apache.tiles.factory org.apache.tiles.startup org.apache.tiles.locale
org.apache.tiles:tiles-jsp = org.apache.tiles.jsp
org.apache.tiles:tiles-servlet = org.apache.tiles.web
org.bouncycastle:bcprov-jdk15on = org.bouncycastle.jce org.bouncycastle.crypto org.bouncycastle.math org.bouncycastle.pqc
org.codeartisans:org.json org.json:json = org.json
org.codehaus.jackson:jackson-mapper-asl = org.codehaus.jackson.map org.codehaus.jackson.node
org.eclipse:yasson = org.eclipse.yasson
org.glassfish:javax.el = javax.el com.sun.el
org.glassfish:javax.json = org.glassfish.json
org.hamcrest:hamcrest = org.hamcrest
org.hibernate:hibernate-core = org.hibernate
org.hibernate:hibernate-validator org.hibernate.validator:hibernate-validator = org.hibernate.validator
org.hsqldb:hsqldb = org.hsqldb
org.jdom:jdom2 = org.jdom2
org.jsoup:jsoup = org.jsoup
org.jxls:jxls = org.jxls
org.jxls:jxls-jexcel = org.jxls.transform.jexcel
org.jxls:jxls-poi = org.jxls.transform.poi
org.jxls:jxls-reader = org.jxls.reader
org.mockito:mockito-core = org.mockito
org.mybatis:mybatis = org.apache.ibatis
org.mybatis:mybatis-spring = org.mybatis.spring
org.projectlombok:lombok = lombok
org.python:jython-standalone = org.python
org.quartz-scheduler:quartz = org.quartz
org.reactivestreams:reactive-streams = org.reactivestreams
org.rosuda.REngine:REngine = org.rosuda.REngine
org.rosuda.REngine:Rserve = org.rosuda.REngine.Rserve
ch.qos.logback:logback-classic = ch.qos.logback.classic
ch.qos.logback:logback-core = ch.qos.logback.core
org.slf4j:slf4j-api = org.slf4j
org.slf4j:slf4j-simple = org.slf4j.simple
org.springframework:spring-aop = org.springframework.aop
org.springframework:spring-beans = org.springframework.beans
org.springframework:spring-context = org.springframework.context org.springframework.stereotype org.springframework.scheduling org.springframework.validation org.springframework.format org.springframework.ui org.springframework.jndi org.springframework.ejb org.springframework.scripting
org.springframework:spring-context-support = org.springframework.mail org.springframework.cache.ehcache org.springframework.cache.jcache org.springframework.scheduling.quartz org.springframework.scheduling.commonj org.springframework.cache.caffeine org.springframework.cache.transaction org.springframework.ui.freemarker org.springframework.ui.velocity org.springframework.ui.jasperreports
org.springframework:spring-core = org.springframework.core org.springframework.util org.springframework.asm org.springframework.cglib
org.springframework:spring-jdbc = org.springframework.jdbc
org.springframework:spring-orm = org.springframework.orm
org.springframework:spring-test = org.springframework.test org.springframework.mock
org.springframework:spring-tx = org.springframework.transaction org.springframework.dao
org.springframework:spring-web = org.springframework.web org.springframework.http
org.springframework:spring-webmvc = org.springframework.web.servlet
org.springframework.data:spring-data-jpa = org.springframework.data.jpa
org.springframework.integration:spring-integration-mail = org.springframework.integration.mail
org.springframework.security:spring-security-config = org.springframework.security.config
org.springframework.security:spring-security-core = org.springframework.security.core org.springframework.security.authentication org.springframework.security.authorization org.springframework.security.access
org.springframework.security:spring-security-taglibs = org.springframework.security.taglibs
org.springframework.security:spring-security-test = org.springframework.security.test
org.springframework.security:spring-security-web = org.springframework.security.web
org.twitter4j:twitter4j-core = twitter4j
org.unbescape:unbescape = org.unbescape
springmodules:spring-modules-validation = org.springmodules.validation
"""

# 클래스 이름이 아니라 URI 로 드러나는 사용 — jar 안의 .tld·spring.schemas 에서 확인한 값
TAGLIB_URIS = (
    ("http://java.sun.com/jsp/jstl/", ("org.apache.taglibs.standard", "javax.servlet.jsp.jstl")),
    ("http://java.sun.com/jstl/", ("org.apache.taglibs.standard", "javax.servlet.jsp.jstl")),
    ("http://tiles.apache.org/tags-tiles", ("org.apache.tiles.jsp",)),
    ("http://www.springframework.org/tags", ("org.springframework.web.servlet",)),
    ("http://www.springframework.org/security/tags", ("org.springframework.security.taglibs",)),
    ("http://egovframework.gov/ctl/ui", ("egovframework.rte.ptl.mvc", "org.egovframe.rte.ptl.mvc")),
)
XML_NAMESPACES = dict((
    ("http://www.springframework.org/schema/mvc", ("org.springframework.web.servlet",)),
    ("http://www.springframework.org/schema/context", ("org.springframework.context",)),
    ("http://www.springframework.org/schema/task", ("org.springframework.context",)),
    ("http://www.springframework.org/schema/aop", ("org.springframework.aop",)),
    ("http://www.springframework.org/schema/tx", ("org.springframework.transaction",)),
    ("http://www.springframework.org/schema/jdbc", ("org.springframework.jdbc",)),
    ("http://www.springframework.org/schema/security", ("org.springframework.security.config",)),
    ("http://www.springframework.org/schema/data/jpa", ("org.springframework.data.jpa",)),
    ("http://www.springframework.org/schema/integration/mail", ("org.springframework.integration.mail",)),
    ("http://mybatis.org/schema/mybatis-spring", ("org.mybatis.spring",)),
    ("http://www.egovframe.go.kr/schema/egov-crypto", ("egovframework.rte.fdl.cryptography",)),
    ("http://maven.egovframe.go.kr/schema/egov-crypto",
     ("egovframework.rte.fdl.cryptography", "org.egovframe.rte.fdl.cryptography")),
    ("http://maven.egovframe.go.kr/schema/egov-access", ("egovframework.rte.fdl.access",)),
))
# 문서 형식 선언으로 드러나는 사용
XML_DOCTYPES = (
    ("-//mybatis.org//DTD ", "org.apache.ibatis"),
    ("-//Apache Software Foundation//DTD Tiles Configuration", "org.apache.tiles.definition"),
)
# 감싼 클래스 → 그 클래스가 직접 부르는 라이브러리 (Spring jar 의 클래스 참조로 확인).
# 이름이 드러나지 않아 '선언만'으로 잘못 보이기 쉬운 것만 적는다.
WRAPPERS = (
    ("org.springframework.web.multipart.commons.", "org.apache.commons.fileupload"),
    ("org.springframework.web.servlet.view.tiles3.", "org.apache.tiles.definition"),
    ("org.springframework.mail.javamail.", "javax.mail"),
    ("org.springframework.scheduling.quartz.", "org.quartz"),
)
# jdbc:<이름>: — 드라이버 클래스를 적지 않아도 URL 로 드라이버가 정해진다
JDBC_URLS = {
    "mysql": "com.mysql", "mariadb": "org.mariadb.jdbc", "postgresql": "org.postgresql",
    "oracle": "oracle.jdbc", "cubrid": "cubrid.jdbc", "tibero": "com.tmax.tibero",
    "h2": "org.h2", "hsqldb": "org.hsqldb", "log4jdbc": "net.sf.log4jdbc",
}
# 파일 이름만으로 읽는 쪽이 정해지는 설정
CONFIG_NAMES = {
    "log4j2.xml": "org.apache.logging.log4j.core", "log4j2.properties": "org.apache.logging.log4j.core",
    "log4j.xml": "org.apache.log4j", "log4j.properties": "org.apache.log4j",
}


def _load():
    table = {}
    for line in _TABLE.strip().splitlines():
        left, right = line.split(" = ")
        for coord in left.split():
            table[coord] = tuple(right.split())
    return table


PACKAGES = _load()
ALL_PREFIXES = frozenset(p for ps in PACKAGES.values() for p in ps)


def packages_of(group, artifact):
    """의존성이 제공하는 패키지 접두어. 확인되지 않은 의존성이면 None."""
    return PACKAGES.get("%s:%s" % (group, artifact)) or PACKAGES.get("*:%s" % artifact)


def owner_prefix(dotted):
    """a.b.c.Type 을 표의 가장 긴 접두어로 바꾼다. 없으면 None.

    선언된 의존성이 아니라 표 전체와 비교한다. 그래야 poi 만 선언된 프로젝트에서
    poi-ooxml 의 클래스를 poi 사용으로 세지 않는다.
    """
    parts = dotted.split(".")
    for n in range(len(parts), 0, -1):
        prefix = ".".join(parts[:n])
        if prefix in ALL_PREFIXES:
            return prefix
    return None
