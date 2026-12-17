/**
 * POST /services/apexrest/admissions/v1/applications                         submit an application
 * GET  /services/apexrest/admissions/v1/applications/APP-000001  + X-Applicant-Email header   check status
 * The email travels in a header so it does not end up in URL logs.
 */
@RestResource(urlMapping='/admissions/v1/applications/*')
global with sharing class ApplicationRestResource {
    @HttpPost
    global static void submit() {
        try {
            ApplicationIntakeService.Submission input = (ApplicationIntakeService.Submission) JSON.deserialize(
                RestContext.request.requestBody.toString(), ApplicationIntakeService.Submission.class
            );
            respond(201, ApplicationIntakeService.submit(input));
        } catch (ApplicationIntakeService.DuplicateApplicationException e) {
            respond(409, new Map<String, String>{ 'error' => e.getMessage() });
        } catch (ApplicationIntakeService.IntakeException e) {
            respond(400, new Map<String, String>{ 'error' => e.getMessage() });
        } catch (JSONException e) {
            respond(400, new Map<String, String>{ 'error' => 'The request is not valid JSON.' });
        } catch (Exception e) {
            System.debug(LoggingLevel.ERROR, e.getMessage() + '\n' + e.getStackTraceString());
            respond(500, new Map<String, String>{ 'error' => 'Something went wrong. Please try again.' });
        }
    }

    @HttpGet
    global static void status() {
        String reference = RestContext.request.requestURI.substringAfterLast('/');
        String email = header('X-Applicant-Email');
        ApplicationIntakeService.StatusResult result = ApplicationIntakeService.findStatus(reference, email);
        if (result == null) respond(404, new Map<String, String>{ 'error' => 'No application matches that reference and email.' });
        else respond(200, result);
    }

    /** Header names can arrive in any capitalization, and Apex map keys are case sensitive. */
    private static String header(String name) {
        for (String key : RestContext.request.headers.keySet()) {
            if (key.equalsIgnoreCase(name)) return RestContext.request.headers.get(key);
        }
        return null;
    }

    private static void respond(Integer code, Object body) {
        RestContext.response.statusCode = code;
        RestContext.response.addHeader('Content-Type', 'application/json');
        RestContext.response.responseBody = Blob.valueOf(JSON.serialize(body));
    }
}
